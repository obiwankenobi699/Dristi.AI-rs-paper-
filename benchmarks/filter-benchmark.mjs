import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { cpus } from 'node:os'
import { performance } from 'node:perf_hooks'
import vm from 'node:vm'

const repo = process.argv[2]
const revision = process.argv[3]
if (!repo || !revision) {
  throw new Error('Usage: node benchmarks/filter-benchmark.mjs <product-repo> <revision>')
}

const requireFromRepo = createRequire(repo + '/package.json')
const ts = requireFromRepo('typescript')
const source = execFileSync('git', ['-C', repo, 'show', revision + ':lib/frame-filter.ts'], {
  encoding: 'utf8',
})
const revisionHash = execFileSync('git', ['-C', repo, 'rev-parse', revision], {
  encoding: 'utf8',
}).trim()
const js = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
}).outputText

// Use a real-world epoch so a zero-initialized cooldown behaves as it does in a browser.
const epochMs = 1700000000000
const clock = { now: epochMs }
class SimulatedDate extends Date {
  static now() { return clock.now }
}
const module = { exports: {} }
// Bind the VM's own Math locally for the large pixel sweep to avoid per-pixel global lookups.
const program = ['--pulses','--study'].includes(process.argv[4]) ? `{ const Math = globalThis.Math; ${js} }` : js
vm.runInNewContext(program, { module, exports: module.exports, Date: SimulatedDate })
const { FrameFilter } = module.exports

const width = 160
const height = 90
const black = new Uint8ClampedArray(width * height * 4)
const white = new Uint8ClampedArray(width * height * 4).fill(255)
const pose = Array.from({ length: 17 }, (_, index) => ({
  x: 30 + index,
  y: index === 0 || index === 11 || index === 12 ? 75 : 30,
  score: 0.9,
}))
const noPose = []

function runScenario(name, { previousMs = 0, intervalMs = 3000, length = 120 } = {}) {
  clock.now = epochMs + previousMs
  const filter = new FrameFilter()
  const reasons = {}
  let sent = 0
  for (let tick = 0; tick < length; tick++) {
    clock.now = epochMs + tick * intervalMs
    const frame = name === 'static' ? black : tick % 2 === 0 ? black : white
    const result = filter.evaluate({
      width,
      height,
      getContext: () => ({ getImageData: () => ({ data: frame }) }),
    }, {
      poseKeypoints: name === 'fall_fixture' ? pose : noPose,
      prevPoseKeypoints: name === 'fall_fixture' ? pose : null,
      faceDetected: false,
      transcript: '',
      frameHeight: height,
    })
    reasons[result.reason] = (reasons[result.reason] || 0) + 1
    if (result.send) sent++
  }
  return { name, opportunities: length, sent, blocked: length - sent, reasons }
}

const names = ['static', 'motion_only', 'fall_fixture']
if (process.argv[4] === '--clock-test') {
  const trials = []
  for (const intervalMs of [3000, 10000]) {
    for (const name of names) {
      for (const previousTicks of [0, 5, 11]) {
        const options = { intervalMs, length: 12 }
        const original = runScenario(name, { ...options, previousMs: previousTicks * intervalMs })
        const corrected = runScenario(name, options)
        const expected = name === 'static' ? 0 : name === 'motion_only' ? 1 : 11
        assert.equal(corrected.sent, expected)
        if (name === 'motion_only' && previousTicks === 5) {
          assert.ok(original.sent > corrected.sent)
        } else {
          assert.equal(original.sent, Math.min(expected, 11 - previousTicks))
        }
        trials.push({ intervalMs, name, previousTicks, original: original.sent, corrected: corrected.sent })
      }
    }
  }
  console.log(JSON.stringify({ revision: revisionHash, opportunitiesPerTrial: 12, trials }, null, 2))
  process.exit(0)
}

// Exhaust every whole-second onset in a five-minute synthetic observation window.
// The label marks a programmed pixel change, never an inferred incident.
function pulse(interval, percent, low, onset) {
  clock.now = epochMs
  const filter = new FrameFilter()
  const pixels = new Uint8ClampedArray(width * height * 4)
  const canvas = { width, height, getContext: () => ({ getImageData: () => ({ data: pixels.slice() }) }) }
  const upright = pose.map(k => ({ ...k, y: 30 }))
  let previous = null, lastForced = -Infinity
  const rows = []
  for (let t = 0; t < 300; t += interval) {
    const active = t >= onset && t < onset + 12
    if (active) {
      for (let i = 0; i < pixels.length * percent / 100; i += 4) pixels[i] ^= 255
    }
    clock.now = epochMs + t * 1000
    const current = active && low ? pose : upright
    const result = filter.evaluate(canvas, {
      poseKeypoints: current, prevPoseKeypoints: previous, faceDetected: true,
      transcript: '', frameHeight: height,
    })
    previous = current
    const forced = t - lastForced > (interval === 3 ? 30 : 60)
    if (forced) lastForced = t
    const motion = active && t > 0 ? percent : 0
    assert.equal(result.debug.motionLevel, motion / 100)
    rows.push({ t, active, motion, selected: forced || result.send })
  }
  return rows
}

// Fixed-seed Fisher-Yates sampling without replacement.
function shuffle(rows, seed) {
  const order = rows.slice()
  for (let i = order.length - 1; i > 0; i--) {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0
    const j = Math.floor(seed / 2 ** 32 * (i + 1))
    ;[order[i], order[j]] = [order[j], order[i]]
  }
  return order
}

function compare(interval, percent, low, after, runs) {
  const misses = []
  const methods = ['live', 'uniform', 'motion', 'random']
  const totals = Object.fromEntries(methods.map(m => [m, { hits: 0, delaySum: 0 }]))
  const phases = Array.from({ length: 4 }, () => ({
    coupled: 0, independent: 0, coupledHits: 0, independentHits: 0,
  }))
  let budget = 0, opportunities = 0, reachable = 0
  const count = (name, sample, k, onset) => {
    assert.equal(sample.length, k)
    assert.equal(new Set(sample).size, k)
    const first = Math.min(...sample.filter(r => r.active).map(r => r.t))
    if (Number.isFinite(first)) {
      totals[name].hits++
      totals[name].delaySum += first - onset
    }
  }
  for (let onset = 0; onset <= 288; onset++) {
    const rows = runs[onset].slice(after ? 1 : 0)
    const live = rows.filter(r => r.selected)
    const k = live.length
    budget += k
    opportunities += rows.length
    reachable += Number(rows.some(r => r.active))
    if (!live.some(r => r.active)) misses.push(onset)
    count('live', live, k, onset)
    count('uniform', live.map((_, i) => rows[Math.floor((i + 0.5) * rows.length / k)]), k, onset)
    const ranked = rows.slice().sort((a, b) => b.motion - a.motion || a.t - b.t)
    count('motion', ranked.slice(0, k), k, onset)
    for (let seed = 1; seed <= 100; seed++) {
      count('random', shuffle(rows, seed).slice(0, k), k, onset)
    }
    phases.forEach((p, i) => {
      const independent = rows.filter(r => (r.t / interval) % 4 === i)
      const coupled = independent.filter(r => r.selected)
      p.independent += independent.length
      p.coupled += coupled.length
      p.independentHits += Number(independent.some(r => r.active))
      p.coupledHits += Number(coupled.some(r => r.active))
    })
  }
  return { interval, percent, low, after, opportunities, budget, reachable, totals, phases, misses }
}

if (process.argv[4] === '--study') {
  const { study } = await import('./robustness.mjs')
  const fallback = /this\.adaptiveMean > 0\.001\s*\? motionLevel \/ this\.adaptiveMean\s*: motionLevel \/ this\.cfg\.motionThreshold/g
  assert.equal(program.match(fallback)?.length, 1)
  const experimental = program.replace(fallback, 'motionLevel / Math.max(this.adaptiveMean, 0.001)')
  const variant = { exports: {} }
  vm.runInNewContext(experimental, { module: variant, exports: variant.exports, Date: SimulatedDate })
  const results = study(FrameFilter, variant.exports.FrameFilter, clock, epochMs, shuffle)
  console.log(JSON.stringify({ revision: revisionHash, synthetic: true, results }, null, 2))
} else if (process.argv[4] === '--pulses') {
  const results = []
  for (const interval of [3, 10]) {
    for (const percent of [1, 2, 4]) {
      for (const low of [false, true]) {
        const runs = Array.from({ length: 289 }, (_, onset) => pulse(interval, percent, low, onset))
        for (const after of [false, true]) results.push(compare(interval, percent, low, after, runs))
      }
    }
  }
  console.log(JSON.stringify({ revision: revisionHash, synthetic: true, seconds: 300,
    duration: 12, onsets: 289, randomSeeds: 100, results }, null, 2))
} else {
  const outcomes = names.map(name => runScenario(name))
  assert.equal(outcomes[0].sent, 0)
  assert.equal(outcomes[1].sent, 1)
  assert.equal(outcomes[2].sent, 119)
  const timings = names.map(name => {
    runScenario(name)
    const samples = []
    for (let repeat = 0; repeat < 20; repeat++) {
      const start = performance.now()
      runScenario(name)
      samples.push(performance.now() - start)
    }
    samples.sort((a, b) => a - b)
    return { name, median_filter_ms_per_120: Math.round((samples[9] + samples[10]) * 500) / 1000 }
  })

  console.log(JSON.stringify({
    revision: revisionHash,
    method: 'Deterministic synthetic frames; filter only; 120 opportunities at simulated 3 s intervals; 160x90 RGBA; 20 timed repetitions after warmup',
    runtime: process.version,
    cpu: cpus()[0].model,
    outcomes,
    timings,
  }, null, 2))
}

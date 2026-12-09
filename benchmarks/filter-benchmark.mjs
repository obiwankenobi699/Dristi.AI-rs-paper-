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
vm.runInNewContext(js, { module, exports: module.exports, Date: SimulatedDate })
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

function runScenario(name) {
  clock.now = epochMs
  const filter = new FrameFilter()
  const reasons = {}
  let sent = 0
  for (let tick = 0; tick < 120; tick++) {
    clock.now = epochMs + tick * 3000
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
  return { name, opportunities: 120, sent, blocked: 120 - sent, reasons }
}

const names = ['static', 'motion_only', 'fall_fixture']
const outcomes = names.map(runScenario)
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

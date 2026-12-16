// Experimental variant only. The product source remains unchanged.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'

export function study(original, bounded, clock, epoch, shuffle) {
  const output = []
  function run(level, duration, condition, trial) {
    let id = 0
    const random = () => createHash('sha256').update([level, duration, condition, trial, id++].join(':')).digest().readUInt32BE() / 2 ** 32
    const start = 300 + (condition === 'quiet' ? trial : Math.floor(random() * 240))
    clock.now = epoch
    const filters = [new original(), new bounded()]
    let previous = null
    const pixels = new Uint8ClampedArray(16000)
    const canvas = { width: 40, height: 100, getContext: () => ({ getImageData: () => ({ data: pixels.slice() }) }) }
    const rows = []
    for (let i = 0; i < 60; i++) {
      const t = i * 10
      clock.now = epoch + t * 1000
      const target = t >= start && t < start + duration
      const noise = condition === 'light' ? 1 : condition === 'busy' ? 5 : 0
      const shake = condition === 'shake' && random() < .05
      const flash = condition === 'flash' && random() < .05
      const extra = condition === 'overlap' && target
      const disturbance = condition === 'negative' && random() < .02
      const count = (target ? level : 0) + noise + (extra ? 30 : 0) + (disturbance ? 20 : 0)
      // Toggle disjoint patches. A frame-wide change models an abrupt lighting step.
      for (let j = 0; j < (flash ? 1000 : shake ? 500 : count); j++) pixels[16*j] ^= 255
      const noisy = condition === 'noisy'
      const current = condition === 'missing' ? [] : Array.from({ length: 17 }, (_, j) =>
        ({ x: j, y: noisy ? random()*100 : 30, score: .9 }))
      const decisions = filters.map(f => f.evaluate(canvas, {
        poseKeypoints: current, prevPoseKeypoints: previous, frameHeight: 100,
        faceDetected: true, transcript: '',
      }))
      previous = current
      rows.push({ t, target, pose: !!current.length, motion: decisions[0].debug.motionLevel,
        original: decisions[0].send || i%7 === 0, bounded: decisions[1].send || i%7 === 0 })
    }
    const a = rows.filter(r => r.original), b = rows.filter(r => r.bounded)
    const ranked = rows.slice().sort((x,y) => y.motion-x.motion)
    const randomOrder = shuffle(rows, Math.floor(random()*2**32))
    const metrics = sample => {
      const times = sample.filter(r => r.target).map(r => r.t)
      return [sample.length, Number(times.length > 0), times.length ? Math.min(...times)-start : 0,
        sample.length-times.length, sample.filter(r => r.pose && r.t%40 === 30).length]
    }
    const result = { original: metrics(a), bounded: metrics(b) }
    for (const [key, sample] of [['a', a], ['b', b]]) {
      const k = sample.length
      const uniform = sample.map((_, j) => rows[Math.floor((j+.5)*60/k)])
      for (const [name, order] of Object.entries({ uniform, random: randomOrder, motion: ranked })) {
        const chosen = order.slice(0,k)
        assert.equal(new Set(chosen).size, k)
        result[key+name] = metrics(chosen)
      }
    }
    return result
  }
  function batch(level, duration, condition) {
    const n = condition === 'quiet' ? 240 : 400
    const sums = {}, diffs = []
    for (let i = 0; i < n; i++) {
      const r = run(level, duration, condition, i)
      for (const [key, values] of Object.entries(r)) {
        sums[key] ??= values.map(() => 0)
        values.forEach((v,j) => { sums[key][j] += v })
      }
      diffs.push(r.bounded[1]-r.original[1])
    }
    const delta = diffs.reduce((s,v) => s+v,0)/n
    const se = Math.sqrt(diffs.reduce((s,v) => s+(v-delta)**2,0)/(n*(n-1)))
    output.push({ level, duration, condition, n, sums, delta,
      ci95: condition === 'quiet' || !duration || !se ? null : [delta-1.96*se,delta+1.96*se] })
  }
  for (const level of [19,20,21,25,30,31,40]) {
    for (const duration of [3,6,12,24,60]) batch(level,duration,'quiet')
  }
  for (const c of ['light','busy','shake','flash','missing','noisy','overlap','negative']) {
    batch(20,c === 'negative' ? 0 : 12,c)
  }
  return output
}

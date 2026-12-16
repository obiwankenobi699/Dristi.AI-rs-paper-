// Real-video component replay of the pinned browser perception and frame filter.
// Usage: node benchmarks/video-benchmark.mjs <Nazar repository> <revision> <output.json>
import { createServer } from 'node:http'
import { readFileSync, createReadStream, readdirSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { createRequire } from 'node:module'
import { join, basename } from 'node:path'

const [repo, revision, output] = process.argv.slice(2)
if (!repo || !revision || !output) throw new Error('Expected repository, revision, output path')
const requireFromRepo = createRequire(join(repo, 'package.json'))
const ts = requireFromRepo('typescript')
const { chromium } = await import(process.env.DRISHTI_PLAYWRIGHT_MODULE || 'playwright')
const pinned = execFileSync('git', ['-C', repo, 'rev-parse', revision], { encoding: 'utf8' }).trim()
const source = execFileSync('git', ['-C', repo, 'show', `${pinned}:lib/frame-filter.ts`], { encoding: 'utf8' })
const filterJs = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText
const mediaDir = process.env.DRISHTI_MEDIA_DIR
if (!mediaDir) throw new Error('Set DRISHTI_MEDIA_DIR to a directory of permissioned MP4 files')
const clips = readdirSync(mediaDir).filter(name => name.endsWith('.mp4')).sort().slice(0, Number(process.env.DRISHTI_CLIP_LIMIT) || undefined)
const interval = Number(process.env.DRISHTI_INTERVAL_S) || 3
if (![3, 10].includes(interval)) throw new Error('DRISHTI_INTERVAL_S must be 3 or 10')
if (!clips.length) throw new Error('No MP4 files found')
if (process.env.DRISHTI_REVERSE === '1') clips.reverse()
const assets = new Map([
  ['/tf.js', requireFromRepo.resolve('@tensorflow/tfjs/dist/tf.min.js')],
  ['/blazeface.js', requireFromRepo.resolve('@tensorflow-models/blazeface/dist/blazeface.min.umd.js')],
  ['/pose.js', requireFromRepo.resolve('@tensorflow-models/pose-detection/dist/pose-detection.min.js')],
])
const server = createServer((req, res) => {
  const url = new URL(req.url, 'http://localhost')
  if (url.pathname === '/') {
    res.writeHead(200, { 'content-type': 'text/html' })
    res.end('<!doctype html><meta charset="utf-8"><script src="/tf.js"></script><script src="/blazeface.js"></script><script src="/pose.js"></script><video id="video" muted playsinline></video><canvas id="canvas" width="640" height="360"></canvas>')
    return
  }
  const path = assets.get(url.pathname)
  if (path) {
    res.writeHead(200, { 'content-type': 'text/javascript' })
    createReadStream(path).pipe(res)
    return
  }
  if (url.pathname.startsWith('/video/')) {
    const name = decodeURIComponent(basename(url.pathname))
    if (!clips.includes(name)) { res.writeHead(404).end(); return }
    const data = readFileSync(join(mediaDir, name))
    const range = req.headers.range?.match(/bytes=(\d+)-(\d*)/)
    if (range) {
      const start = Number(range[1]), end = range[2] ? Math.min(Number(range[2]), data.length - 1) : data.length - 1
      res.writeHead(206, { 'content-type': 'video/mp4', 'content-range': `bytes ${start}-${end}/${data.length}`, 'accept-ranges': 'bytes', 'content-length': end - start + 1 })
      res.end(data.subarray(start, end + 1))
    } else {
      res.writeHead(200, { 'content-type': 'video/mp4', 'content-length': data.length, 'accept-ranges': 'bytes' })
      res.end(data)
    }
    return
  }
  res.writeHead(404).end()
})
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve))
const address = `http://127.0.0.1:${server.address().port}`
let browser
try {
  browser = await chromium.launch({ headless: true,
    ...(process.env.DRISHTI_CHROMIUM ? { executablePath: process.env.DRISHTI_CHROMIUM } : {}),
    args: ['--no-sandbox'] })
  const page = await browser.newPage()
  page.on('console', msg => { if (msg.type() === 'error') process.stderr.write(`browser: ${msg.text()}\n`) })
  await page.goto(address, { waitUntil: 'load' })
  const results = await page.evaluate(async ({ clips, filterJs, interval }) => {
    const video = document.querySelector('#video')
    const canvas = document.querySelector('#canvas')
    const ctx = canvas.getContext('2d', { willReadFrequently: true })
    const epoch = 1700000000000
    const clock = { now: epoch }
    class SimulatedDate extends Date { static now() { return clock.now } }
    const mod = { exports: {} }
    new Function('module', 'exports', 'Date', filterJs)(mod, mod.exports, SimulatedDate)
    const { FrameFilter } = mod.exports
    await tf.ready()
    const face = await blazeface.load({ maxFaces: 1, scoreThreshold: 0.5 })
    const seek = time => new Promise((resolve, reject) => {
      if (Math.abs(video.currentTime - time) < 0.001 && video.readyState >= 2) { resolve(); return }
      const timeout = setTimeout(() => reject(new Error(`seek timeout at ${time}`)), 15000)
      video.addEventListener('seeked', () => { clearTimeout(timeout); resolve() }, { once: true })
      video.currentTime = time
    })
    const output = []
    for (const name of clips) {
      video.src = `/video/${encodeURIComponent(name)}`
      await new Promise((resolve, reject) => {
        video.addEventListener('loadedmetadata', resolve, { once: true })
        video.addEventListener('error', () => reject(new Error(`decode ${name}`)), { once: true })
      })
      const pose = await poseDetection.createDetector(poseDetection.SupportedModels.MoveNet, {
        modelType: poseDetection.movenet.modelType.SINGLEPOSE_LIGHTNING,
        enableSmoothing: true,
        minPoseScore: 0.3,
      })
      try {
        ctx.clearRect(0, 0, canvas.width, canvas.height)
        const rows = []
        // FrameFilter records Date.now() at construction for its warmup.
        clock.now = epoch
        const filter = new FrameFilter()
        let previousPose = null, lastForced = epoch - 100000
        const duration = video.duration
        for (let t = 0; t < duration - 0.25; t += interval) {
          await seek(t)
          const modelStart = performance.now()
          const faces = await face.estimateFaces(video, false)
          const poses = await pose.estimatePoses(video)
          const keypoints = poses[0]?.keypoints?.map(k => ({ x: k.x, y: k.y, score: k.score ?? 0, name: k.name })) ?? []
          const modelMs = performance.now() - modelStart
          ctx.clearRect(0, 0, 640, 360)
          const w = video.videoWidth, h = video.videoHeight, scale = Math.min(640 / w, 360 / h)
          ctx.drawImage(video, (640 - w * scale) / 2, (360 - h * scale) / 2, w * scale, h * scale)
          clock.now = epoch + t * 1000
          const forced = clock.now - lastForced > (interval === 3 ? 30000 : 60000)
          if (forced) lastForced = clock.now
          const start = performance.now()
          const result = filter.evaluate(canvas, {
            poseKeypoints: keypoints, prevPoseKeypoints: previousPose,
            faceDetected: faces.length > 0, faceConfidence: faces[0]?.probability,
            transcript: '', frameHeight: canvas.height,
          })
          const filterMs = performance.now() - start
          rows.push({ t, face: faces.length > 0, pose: keypoints.length > 0, motion: result.debug.motionLevel, gate: result.send,
            forced, selected: result.send || forced, reason: result.reason, score: result.score,
            modelMs: Math.round(modelMs * 1000) / 1000, filterMs: Math.round(filterMs * 1000) / 1000 })
          previousPose = keypoints
        }
        output.push({ name, duration, rows })
      } finally {
        pose.dispose()
      }
    }
    return output
  }, { clips, filterJs, interval })
  const summarized = results.map(({ name, duration, rows }) => ({
    name, duration_s: duration,
    sha256: createHash('sha256').update(readFileSync(join(mediaDir, name))).digest('hex'),
    opportunities: rows.length,
    gate_accepted: rows.filter(r => r.gate).length,
    forced: rows.filter(r => r.forced).length,
    selected: rows.filter(r => r.selected).length,
    face_positive: rows.filter(r => r.face).length,
    pose_positive: rows.filter(r => r.pose).length,
    reasons: rows.reduce((a, r) => (a[r.reason] = (a[r.reason] ?? 0) + 1, a), {}),
    rows,
  }))
  const result = { source_revision: pinned, clock_reset_before_filter: true, pose_per_clip: true, interval_s: interval, mode: `synchronized sampled-frame component replay, ${interval} s per clip, 640x360 canvas, no remote model`,
    browser: browser.version(), model_config: 'BlazeFace maxFaces=1 scoreThreshold=0.5; MoveNet SINGLEPOSE_LIGHTNING smoothing=true minPoseScore=0.3', clips: summarized }
  const { writeFileSync } = await import('node:fs')
  writeFileSync(output, JSON.stringify(result, null, 2) + '\n', { flag: 'wx' })
  process.stdout.write(JSON.stringify(summarized.map(({ name, opportunities, gate_accepted, forced, selected }) => ({ name, opportunities, gate_accepted, forced, selected })), null, 2) + '\n')
} finally {
  if (browser) await browser.close()
  await new Promise(resolve => server.close(resolve))
}

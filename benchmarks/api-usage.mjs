// Bounded synthetic-image usage test of the pinned live action; no camera frame is sent.
// Usage: node benchmarks/api-usage.mjs <Nazar repository> <revision> <output.json>
import { createRequire } from 'node:module'
import { execFileSync } from 'node:child_process'
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { deflateSync } from 'node:zlib'

const [repo, revision, output] = process.argv.slice(2)
if (!repo || !revision || !output) throw new Error('Expected repository, revision, output path')
const requireFromRepo = createRequire(join(repo, 'package.json'))
const ts = requireFromRepo('typescript')
const OpenAI = requireFromRepo('openai').default
const pinned = execFileSync('git', ['-C', repo, 'rev-parse', revision], { encoding: 'utf8' }).trim()
const source = execFileSync('git', ['-C', repo, 'show', `${pinned}:app/pages/realtimeStreamPage/actions.ts`], { encoding: 'utf8' })
const js = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } }).outputText
const envText = readFileSync(join(repo, '.env'), 'utf8')
const key = envText.match(/^OPENAI_API_KEY\s*=\s*["']?([^\r\n"']+)/m)?.[1]?.trim()
if (!key) throw new Error('OPENAI_API_KEY unavailable; no requests made')

function crc32(data) {
  let crc = -1
  for (const byte of data) {
    crc ^= byte
    for (let i = 0; i < 8; i++) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0)
  }
  return (crc ^ -1) >>> 0
}
function chunk(type, data) {
  const name = Buffer.from(type)
  const size = Buffer.alloc(4); size.writeUInt32BE(data.length)
  const checksum = Buffer.alloc(4); checksum.writeUInt32BE(crc32(Buffer.concat([name, data])))
  return Buffer.concat([size, name, data, checksum])
}
const width = 128, height = 128
const rows = Buffer.alloc((width * 3 + 1) * height)
for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
  const at = y * (width * 3 + 1) + 1 + x * 3
  const value = (x > 52 && x < 76 && y > 36 && y < 103) ? 55 : 220
  rows.fill(value, at, at + 3)
}
const ihdr = Buffer.alloc(13)
ihdr.writeUInt32BE(width, 0); ihdr.writeUInt32BE(height, 4); ihdr[8] = 8; ihdr[9] = 2
const png = Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(rows)), chunk('IEND', Buffer.alloc(0))])
const image = `data:image/png;base64,${png.toString('base64')}`
const results = []
for (const model of ['gpt-4o', 'gpt-4o-mini']) {
  let usage
  class CapturingOpenAI extends OpenAI {
    constructor(options) {
      super(options)
      const create = this.chat.completions.create.bind(this.chat.completions)
      this.chat.completions.create = async (...args) => {
        const response = await create(...args)
        usage = response.usage
        return response
      }
    }
  }
  const module = { exports: {} }
  new Function('require', 'module', 'exports', 'process', 'console', js)(
    name => name === 'openai' ? { default: CapturingOpenAI } : requireFromRepo(name),
    module, module.exports, { env: { OPENAI_API_KEY: key, OPENAI_MODEL: model } },
    { error() {} },
  )
  for (let replicate = 1; replicate <= 2; replicate++) {
    usage = undefined
    const start = performance.now()
    const result = await module.exports.detectEvents(image, '', undefined, 'Synthetic Camera')
    const row = { model, replicate, latency_ms: Math.round(performance.now() - start),
      ok: !result.error, usage: usage ?? null, event_count: result.events?.length ?? 0 }
    results.push(row)
    process.stdout.write(JSON.stringify(row) + '\n')
    if (result.error) break
  }
}
writeFileSync(output, JSON.stringify({ source_revision: pinned, stimulus: 'procedural 128x128 RGB PNG; no footage',
  method: 'pinned detectEvents action; low-detail image; two requests per model; response usage only, not provider billing',
  results }, null, 2) + '\n')

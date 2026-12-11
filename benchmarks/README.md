# Component evaluation artifacts

`video-benchmark.mjs` replays the pinned browser face detector, pose detector,
and frame filter on the 14 MP4 files in the private product repository. It
records each clip's SHA-256 hash and each scheduled decision in
`video-results.json` (3 s) and `video-results-10s.json` (10 s). It resets state
between clips and synchronizes pose inference to each seek; the production UI
uses an asynchronous perception loop. The files have no verified event labels,
so these outputs measure selection, not event accuracy.

The runner requires Node.js, Playwright with Chromium, and the product's pinned
dependencies. Set `DRISHTI_PLAYWRIGHT_MODULE` to an absolute Playwright module
path only if Node cannot resolve `playwright`; set `DRISHTI_CHROMIUM` only if its
browser is outside Playwright's default cache. Then run, from the paper root:

```sh
node benchmarks/video-benchmark.mjs /path/to/Nazar-AI c508ad9dc9d49997286293a27ac3cb1b7ea41cb4 benchmarks/video-results.json
DRISHTI_INTERVAL_S=10 node benchmarks/video-benchmark.mjs /path/to/Nazar-AI c508ad9dc9d49997286293a27ac3cb1b7ea41cb4 benchmarks/video-results-10s.json
```

`api-usage.mjs` executes the pinned live action twice for each of `gpt-4o` and
`gpt-4o-mini` with a procedural PNG. It reads `OPENAI_API_KEY` from the private
product `.env` into memory and never writes it. It saves response token usage,
not provider charges, to `api-usage-results.json`. No clip frame is sent. Run
only with an authorized API account:

```sh
node benchmarks/api-usage.mjs /path/to/Nazar-AI c508ad9dc9d49997286293a27ac3cb1b7ea41cb4 benchmarks/api-usage-results.json
```

The pinned product source and MP4s are private. The public hashes and counters
permit matching and audit, but independent reruns require controlled access.
No footage, credential, provider billing export, or verified event label is
included here.

# Component evaluation artifacts

`video-benchmark.mjs` replays the pinned browser face detector, pose detector,
and frame filter on the 14 MP4 files in the private product repository. It
records each clip's SHA-256 hash and each scheduled decision in
`video-results.json` (3 s) and `video-results-10s.json` (10 s). The archived runner
at paper revision 4582bde reset the clock too late. The corrected runner
resets it before filter construction. Both synchronize pose inference to each
seek. The production UI
uses an asynchronous perception loop. The files have no verified event labels,
so these outputs measure selection, not event accuracy.

The runner requires Node.js, Playwright with Chromium, and the product's pinned
dependencies. Set `DRISHTI_PLAYWRIGHT_MODULE` to an absolute Playwright module
path only if Node cannot resolve `playwright`; set `DRISHTI_CHROMIUM` only if its
browser is outside Playwright's default cache. Then run, from the paper root:

```sh
node benchmarks/video-benchmark.mjs /path/to/Nazar-AI c508ad9dc9d49997286293a27ac3cb1b7ea41cb4 /tmp/corrected-video-results.json
DRISHTI_INTERVAL_S=10 node benchmarks/video-benchmark.mjs /path/to/Nazar-AI c508ad9dc9d49997286293a27ac3cb1b7ea41cb4 /tmp/corrected-video-results-10s.json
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

## Selection and background indexing

Run the paired analysis with Python 3 from the paper root. It uses only the
two saved JSON traces and the standard library. No footage or API is required.

```sh
python3 benchmarks/selection-analysis.py > /tmp/drishti-selection.json
diff -u benchmarks/selection-results.json /tmp/drishti-selection.json
```

The script checks clip matching, timing, forced flags, selection and recorded
totals. Each clip starts at opportunity one. For each suffix 1 through 4,
take that opportunity and every fourth one thereafter. Independent counts
require pose keypoints. Coupled counts also require live selection. Suffix 4
models a fresh counter. The other offsets change only the indexing schedule.
Startup and later count forced checks that added a selection beyond the gate.
Clip entries use the original SHA-256 values. Counts exclude event ingestion
and do not measure writes, relevance or event recall.

Use only permissioned footage for a new replay. Keep the archived JSON files
unchanged. The analysis reconstructs the original warmup from the preceding
clip's last timestamp and rejects outputs marked with the corrected clock.
The after counts omit warmup rows without recomputing filter history.

Run the synthetic initialization test without footage using Node and the
product TypeScript dependency. Compare stdout with clock-results.json.

    node benchmarks/filter-benchmark.mjs /path/to/Nazar-AI c508ad9dc9d49997286293a27ac3cb1b7ea41cb4 --clock-test

Each pair changes only the construction timestamp. The original condition
sets it ahead by previousTicks intervals. The corrected condition sets it to
the first observation time. Counts are gate acceptances out of 12.

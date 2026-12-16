# Component evaluation artifacts

## Synthetic onset sweep

From the paper root, use Node.js and the private product checkout's TypeScript
dependency. The script reads the Git object at the specified revision. No
camera, video, trained detector, remote service or provider credentials are used.

```sh
repo=/path/to/Nazar-AI
rev=c508ad9dc9d49997286293a27ac3cb1b7ea41cb4
node benchmarks/filter-benchmark.mjs "$repo" "$rev" --pulses > /tmp/pulses.json
diff -u benchmarks/comparison-results.json /tmp/pulses.json
python3 benchmarks/evaluation-tests.py
python3 figures/coverage.py
python3 figures/initialization.py
```

The final two commands use Pycairo. The tests and both graphs work from
the archived JSON without the private checkout. The two graphs cover
different experiments. The pulse sweep always resets the clock first.

Each synthetic five-minute run contains one 12-second interval. The first
1%, 2% or 4% of red-channel values toggle at each in-window observation.
This is a grid-specific stimulus. The two grids do not decode a common video.
The foreground is the only motion source, favoring offline motion ranking.
The fixed neutral skeleton and the supplied low-body variant are synthetic.
All trials have a positive face flag and nonempty pose keypoints.

For every condition, `budget` is the total number selected across 289 starts.
The comparator count is matched within each run. Random selection uses
Fisher--Yates with the LCG specified in the script, restarting seeds 1--100
for each run. Divide random hits by 100 for the mean count. Divide each
delaySum by its corresponding hits for conditional delay in seconds.
The `misses` list gives live misses by onset second. `after` excludes the
initial observation from scoring and rematches the budget without changing
history or phase. Phase array entries correspond to first positions 1--4.
Candidates are counted across all opportunities, including outside the target.
These are complete finite sweeps, not independent recording samples.

## Corrected video replay

The archived 14 clips lack verified permission. The current runner requires a
separate directory of authorized MP4s and refuses to overwrite results.
Use distinct SHA-256 inputs and fresh output paths. It resets the clock,
filter, canvas, pose history, MoveNet instance and forced timer for every
clip. It synchronizes hints to each seek, unlike the asynchronous live UI.
The browser may fetch detector weights at initialization. The following
commands are for a future permissioned study and were not run on footage.

The runner requires Node.js, Playwright with Chromium, and the product's pinned
dependencies. Set `DRISHTI_PLAYWRIGHT_MODULE` to an absolute Playwright module
path only if Node cannot resolve `playwright`; set `DRISHTI_CHROMIUM` only if its
browser is outside Playwright's default cache. Then run, from the paper root:

```sh
export DRISHTI_MEDIA_DIR=/path/to/authorized-mp4s
out=$(mktemp -d)
for dt in 3 10; do
  for order in 0 1; do
    DRISHTI_INTERVAL_S="$dt" DRISHTI_REVERSE="$order" node benchmarks/video-benchmark.mjs "$repo" "$rev" "$out/$dt-$order.json"
  done
done
python3 benchmarks/selection-analysis.py --corrected "$out/3-0.json" "$out/10-0.json" --reverse "$out/3-1.json" "$out/10-1.json"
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
unchanged. The default analysis reconstructs the original warmup from the preceding
clip's last timestamp and rejects outputs marked with the corrected clock.
The after counts omit warmup rows without recomputing filter history.

Run the synthetic initialization test without footage using Node and the
product TypeScript dependency. Compare stdout with clock-results.json.

    node benchmarks/filter-benchmark.mjs /path/to/Nazar-AI c508ad9dc9d49997286293a27ac3cb1b7ea41cb4 --clock-test

Each pair changes only the construction timestamp. The original condition
sets it ahead by previousTicks intervals. The corrected condition sets it to
the first observation time. Counts are gate acceptances out of 12.

## Future local CAVIAR study

No dataset is bundled or downloaded by the preparation script. Review the
[official project terms](https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1/)
and required attribution to the EC Funded CAVIAR project/IST 2001 37540.
Keep the recordings, XML, manifest and converted files in controlled storage.
The original data provider lists CC BY-SA. Verify institutional requirements
and the scope of any derivative release before publishing.

Prepare a JSON file beside the local media using this structure. The single
pair illustrates paths. The role list is an example, not a dataset-wide mapping.

```json
{
  "roles": ["walker"],
  "excluded": [],
  "pairs": [
    {"name": "Walk1", "video": "Walk1/Walk1.mpg", "xml": "Walk1/wk1gt.xml",
     "source": "https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1/Walk1/"}
  ]
}
```

Inventory both sites and choose a single annotation version for each view.
Record excluded views and reasons under `excluded`. Freeze the reviewed
person-role list before scoring. Use official sequence names including
the Lisbon suffixes `cor` and `front` so paired views share a recording key.
Check the manifest groups against the site catalog. Only unambiguous
single-hypothesis objects with reviewed roles and known movement labels
contribute. A track means a distinct eligible ID within one view. Movement
intervals are contiguous half-open frame ranges for one ID and label.
An excluded observation splits an interval. Check annotation coverage and
inspect sample decoded frames at movement transitions for each recording.
Frame counts alone cannot prove content alignment.

The following commands assume the repo, rev and out variables defined above.
The output directory for preparation must be new. Use FFmpeg with libx264
and a compatible browser. Never pass private source videos to this workflow.

```sh
python3 benchmarks/prepare-caviar.py /local/pairs.json /local/prepared
export DRISHTI_MEDIA_DIR=/local/prepared/media
out=$(mktemp -d)
for dt in 3 10; do
  for order in 0 1; do
    DRISHTI_INTERVAL_S="$dt" DRISHTI_REVERSE="$order" node benchmarks/video-benchmark.mjs "$repo" "$rev" "$out/$dt-$order.json"
  done
done
python3 benchmarks/labeled-analysis.py /local/prepared/manifest.json --corrected "$out/3-0.json" "$out/10-0.json" --reverse "$out/3-1.json" "$out/10-1.json" > "$out/study.json"
```

The runner keeps the historical 0.25-second end margin. Corrected traces
must match in forward and reverse order, excluding wall timings. The motion
baseline sorts by recorded filter motion (rounded to three decimals), ties
by time. Python random samples without replacement for seeds 1 to 100.
For each policy, divide hits by intervals or reachable, track hits by tracks,
and summed delay by hits. Use undefined for a zero denominator. Misses equal
intervals minus hits. Paired differences in overall interval coverage use
10,000 draws of whole recordings with replacement, seed 20261216. Both
views contribute together to the pooled numerator and denominator.
The 95% interval uses ordered draws 250 and 9750 and is omitted for a single
recording. Do not treat timing-grid variants as independent observations.

## Continuous denominator experiment

Use the same repo and rev as for the onset sweep.

```sh
node benchmarks/filter-benchmark.mjs "$repo" "$rev" --study > /tmp/study.json
diff -u benchmarks/robustness-results.json /tmp/study.json
/usr/bin/python3 figures/robustness.py
```

The study replaces exactly one denominator expression in a second in-memory
copy of the transpiled filter. It leaves the product checkout unchanged.
The JSON stores motion level in thousandths and duration in seconds.
Each sums array contains selections, covered runs, summed first-hit delays
in seconds, out-of-window selections and position-four indexing candidates.
Divide delay by hits only when hits are positive. Subtract hits from n for
misses except in the negative control, which has no target. Prefixes a
and b match the original and modified budgets respectively. The random
baseline uses one shuffle per sequence shared across the two budgets.
The seed stream uses SHA-256 of level, duration, condition, trial and draw
index. The disturbance simulations are pixel proxies. No trained pose
detector, real camera, network request or downstream classifier is involved.

The quiet sweep enumerates all 240 starts per cell. Other conditions have
400 paired trials each. delta is the difference in hit proportions and ci95
is a normal approximation based on paired standard errors. Null denotes
an exhaustive grid, no target or zero observed paired variance. Intervals
are descriptive and unadjusted for multiple comparisons.

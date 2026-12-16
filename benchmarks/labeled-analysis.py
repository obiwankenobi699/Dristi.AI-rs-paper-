"""Score corrected local replays against reviewed CAVIAR movement intervals."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import statistics
import subprocess
import sys


def measure(spans, times):
    hits = delay = 0
    tracks = set()
    for obj, _, a, b in spans:
        first = min((t for t in times if a <= t < b), default=None)
        if first is not None:
            hits += 1
            delay += first - a
            tracks.add(obj)
    return [hits, len(tracks), delay / 25]


def score(clip, labels, after):
    spans = labels['intervals']
    rows = clip['rows'][int(after):]
    times = [r['t'] * 25 for r in rows]
    live = [i for i, r in enumerate(rows) if r['selected']]
    n, k = len(rows), len(live)
    metrics = dict(intervals=len(spans), tracks=len({s[0] for s in spans}),
                   reachable=measure(spans, times)[0], budget=k, opportunities=n)

    def sample(indices):
        if len(indices) != k or len(set(indices)) != k:
            raise ValueError('Unequal sample budget')
        return measure(spans, [times[i] for i in indices])

    methods = dict(live=sample(live),
                   uniform=sample([int((i+.5)*n/k) for i in range(k)]),
                   motion=sample(sorted(range(n), key=lambda i: -rows[i]['motion'])[:k]))
    draws = [sample(random.Random(seed).sample(range(n), k)) for seed in range(1, 101)]
    methods['random'] = list(map(statistics.mean, zip(*draws)))
    for phase in range(4):
        candidates = [i for i, r in enumerate(rows) if r['pose'] and (i+int(after)) % 4 == phase]
        for prefix, indices in [('independent', candidates), ('coupled', [i for i in candidates if i in live])]:
            key = prefix + str(phase+1)
            metrics[key + '_candidates'] = len(indices)
            methods[key] = measure(spans, [times[i] for i in indices])
    for key, (hits, tracks, delay) in methods.items():
        metrics.update({key: hits, key+'_tracks': tracks, key+'_delay_sum_s': delay})
    return metrics


def summarize(groups):
    totals = {key: sum(g[key] for g in groups) for key in groups[0]}
    pairs = [('live', key) for key in ('uniform', 'motion', 'random')]
    pairs += [('independent'+str(i), 'coupled'+str(i)) for i in range(1, 5)]
    rng = random.Random(20261216)
    diffs = {a+'-'+b: [] for a, b in pairs}
    for _ in range(10000):
        draw = rng.choices(groups, k=len(groups))
        denominator = sum(g['intervals'] for g in draw)
        for a, b in pairs:
            diffs[a+'-'+b].append(sum(g[a]-g[b] for g in draw)/denominator)
    estimates = {}
    for a, b in pairs:
        key = a+'-'+b
        values = sorted(diffs[key])
        estimates[key] = dict(delta=(totals[a]-totals[b])/totals['intervals'],
                              ci95=[values[249], values[9749]] if len(groups)>1 else None)
    return dict(recordings=len(groups), totals=totals, paired_coverage=estimates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--corrected', nargs=2, required=True)
    parser.add_argument('--reverse', nargs=2, required=True)
    args = parser.parse_args()
    subprocess.run([sys.executable, Path(__file__).with_name('selection-analysis.py'),
                    '--corrected', *args.corrected, '--reverse', *args.reverse],
                   check=True, stdout=subprocess.DEVNULL)
    labels = json.loads(args.manifest.read_text())['clips']
    output = {}
    for dt, path in zip([3, 10], args.corrected):
        clips = json.loads(Path(path).read_text())['clips']
        if set(labels) != {c['sha256'] for c in clips}:
            raise ValueError('Replay hashes differ from manifest')
        for after in [False, True]:
            groups = defaultdict(lambda: defaultdict(float))
            for clip in clips:
                entry = labels[clip['sha256']]
                if abs(clip['duration_s']*25-entry['frames']) > 0.5:
                    raise ValueError('Duration mismatch')
                for key, value in score(clip, entry, after).items():
                    groups[entry['group']][key] += value
            output[f'{dt}s_{"after" if after else "all"}'] = summarize(list(groups.values()))
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()

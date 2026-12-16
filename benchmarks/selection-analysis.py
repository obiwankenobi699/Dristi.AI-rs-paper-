"""Paired analysis of recorded selections and background indexing eligibility."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REVISION = 'c508ad9dc9d49997286293a27ac3cb1b7ea41cb4'


def analyze(clip, interval, previous_end):
    rows = clip['rows']
    period = 33 if interval == 3 else 70
    for i, row in enumerate(rows):
        assert row['t'] == i * interval
        assert row['forced'] == (row['t'] % period == 0)
        assert row['selected'] == (row['gate'] or row['forced'])
    # Original runner (4582bde) initialized the filter before rewinding time.
    warmup = [r for r in rows if r['t'] - previous_end < 1.5]
    assert all(r['reason'] == 'no_motion' and not r['gate'] for r in warmup)
    counts = {k: sum(r[k] for r in rows) for k in ('gate', 'forced', 'selected')}
    assert len(rows) == clip['opportunities'] and rows
    assert counts['gate'] == clip['gate_accepted']
    assert all(counts[k] == clip[k] for k in ('forced', 'selected'))
    counts.update(warmup=len(warmup), fully_in_warmup=int(len(warmup) == len(rows)))
    extra = [r for r in rows if r['forced'] and not r['gate']]
    counts.update(opportunities=len(rows), startup=sum(r['t'] == 0 for r in extra),
                  later=sum(r['t'] > 0 for r in extra))
    # One-based opportunity counter. Phase 4 matches a fresh session.
    for phase in range(1, 5):
        candidates = [r for r in rows[phase-1::4] if r['pose']]
        counts[f'independent_{phase}'] = len(candidates)
        counts[f'coupled_{phase}'] = sum(r['selected'] for r in candidates)
    after = [r for r in rows[3::4] if r['pose'] and r['t'] - previous_end >= 1.5]
    counts['independent_after'] = len(after)
    counts['coupled_after'] = sum(r['selected'] for r in after)
    return counts


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--corrected', nargs=2, type=Path, metavar=('THREE', 'TEN'))
parser.add_argument('--reverse', nargs=2, type=Path, metavar=('THREE', 'TEN'))
args = parser.parse_args()
if args.reverse and not args.corrected:
    parser.error('--reverse requires --corrected')
paths = args.corrected or [ROOT / 'video-results.json', ROOT / 'video-results-10s.json']


def decisions(data):
    keys = ('t', 'face', 'pose', 'motion', 'gate', 'forced', 'selected', 'reason', 'score')
    return {c['sha256']: [tuple(r[k] for k in keys) for r in c['rows']] for c in data['clips']}


results = {}
for idx, (seconds, path) in enumerate(zip((3, 10), paths)):
    data = json.loads(path.read_text())
    assert data['source_revision'] == REVISION
    if args.corrected:
        assert data['clock_reset_before_filter'] and data['pose_per_clip']
        assert data['interval_s'] == seconds
        if args.reverse:
            reverse = json.loads(args.reverse[idx].read_text())
            for field in ('source_revision', 'clock_reset_before_filter', 'pose_per_clip',
                          'interval_s', 'browser', 'model_config'):
                assert data[field] == reverse[field]
            assert list(decisions(data)) == list(reversed(decisions(reverse)))
            assert decisions(data) == decisions(reverse), 'Clip order changed decisions'
    else:
        assert 'clock_reset_before_filter' not in data, 'Expected original 4582bde traces'
    clips = {}
    previous_end = 0
    for clip in data['clips']:
        clips[clip['sha256']] = analyze(clip, seconds, previous_end)
        previous_end = 0 if args.corrected else clip['rows'][-1]['t']
    assert clips and len(clips) == len(data['clips'])
    if not args.corrected:
        assert len(clips) == 14
    totals = {k: sum(c[k] for c in clips.values()) for k in next(iter(clips.values()))}
    represented = {k: sum(c[k] > 0 for c in clips.values()) for k in totals}
    results[seconds] = dict(totals=totals, clips_with_nonzero_count=represented, clips=clips)
assert results[3]['clips'].keys() == results[10]['clips'].keys()
print(json.dumps(results, indent=2))

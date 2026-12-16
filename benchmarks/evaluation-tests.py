"""Offline checks for synthetic results and corrected replay analysis."""
import json
from pathlib import Path
import subprocess
import runpy
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / 'comparison-results.json').read_text())


class SweepTests(unittest.TestCase):
    def test_continuous_denominator(self):
        data = json.loads((ROOT / 'robustness-results.json').read_text())
        self.assertEqual(data['revision'], DATA['revision'])
        self.assertEqual(sum(r['n'] for r in data['results']), 11600)
        for row in data['results']:
            totals = row['sums']
            for key, prefix in [('original', 'a'), ('bounded', 'b')]:
                for method in ['uniform', 'motion', 'random']:
                    self.assertEqual(totals[key][0], totals[prefix+method][0])
            if row['condition'] != 'quiet':
                continue
            # Derive coverage from the exact grid without executing filter code.
            level = row['level']
            for name in ['original', 'bounded']:
                hits = delay = 0
                for start in range(300, 540):
                    ticks = [t for t in range(300, 600, 10) if start <= t < start+row['duration']]
                    for j, t in enumerate(ticks):
                        admitted = level >= 20 and (name == 'bounded' or level > 30 or j > 0)
                        if admitted or t % 70 == 0:
                            hits += 1
                            delay += t - start
                            break
                self.assertEqual([hits, delay], totals[name][1:3])

    def test_grid(self):
        expected = {(dt, p, low, after) for dt in [3, 10] for p in [1, 2, 4]
                    for low in [False, True] for after in [False, True]}
        self.assertEqual(len(DATA['results']), len(expected))
        for row in DATA['results']:
            dt, p, low, after = (row[k] for k in ('interval', 'percent', 'low', 'after'))
            expected.remove((dt, p, low, after))
            times = range(dt if after else 0, 300, dt)
            self.assertEqual(row['opportunities'], 289 * len(times))
            self.assertEqual(row['reachable'], 289)
            self.assertEqual(row['totals']['motion']['hits'], 289)
            misses = []
            for a in range(289):
                window = [t for t in times if a <= t < a + 12]
                forced = any(t % (33 if dt == 3 else 70) == 0 for t in window)
                # Only a single late 2% update can fail to reach the score threshold.
                weak = p == 2 and not low and dt == 10 and a > 180 and len(window) == 1
                if not forced and (p == 1 or weak):
                    misses.append(a)
            self.assertEqual(misses, row['misses'])
            self.assertEqual(289 - len(misses), row['totals']['live']['hits'])
            for phase, stats in enumerate(row['phases']):
                ticks = [t for t in times if (t // dt) % 4 == phase]
                hits = sum(any(a <= t < a + 12 for t in ticks) for a in range(289))
                self.assertEqual(stats['independentHits'], hits)
                self.assertEqual(stats['independent'], len(ticks) * 289)
                self.assertLessEqual(stats['coupledHits'], hits)
                self.assertLessEqual(stats['coupled'], stats['independent'])

    def test_local_labels(self):
        prepare = runpy.run_path(str(ROOT / 'prepare-caviar.py'))
        analysis = runpy.run_path(str(ROOT / 'labeled-analysis.py'))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.xml'
            obj = ('<object id="1"><hypothesislist><hypothesis><role>walker</role>'
                   '<movement>walking</movement></hypothesis></hypothesislist></object>')
            path.write_text('<dataset>' + ''.join(
                f'<frame number="{i}"><objectlist>{obj if i != 1 else ""}</objectlist></frame>'
                for i in range(4)) + '</dataset>')
            labels = prepare['labels'](path, 4, ['walker'])
            self.assertEqual(labels['intervals'], [['1', 'walking', 0, 1], ['1', 'walking', 2, 4]])
            with self.assertRaises(ValueError):
                prepare['labels'](path, 3, ['walker'])
            clip = dict(rows=[dict(t=0, motion=0, pose=True, selected=True)])
            stats = analysis['score'](clip, labels, False)
            self.assertEqual((stats['live'], stats['live_tracks'], stats['reachable']), (1, 1, 1))
            self.assertEqual(analysis['score'](clip, labels, True)['budget'], 0)
            second = dict(stats, live=0)
            result = analysis['summarize']([stats, second])
            self.assertEqual(result['paired_coverage']['live-uniform'],
                             dict(delta=-0.25, ci95=[-0.5, 0.0]))

    def test_analyzer(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory) / str(i) for i in range(4)]
            for index, dt in enumerate([3, 10, 3, 10]):
                row = dict(t=0, face=False, pose=False, motion=0, forced=True, gate=False,
                           selected=True, reason='no_motion', score=0)
                clips = [dict(sha256=k, rows=[row], opportunities=1, forced=1,
                              gate_accepted=0, selected=1) for k in ['a', 'b']]
                data = dict(source_revision=DATA['revision'], interval_s=dt, browser='test',
                            clock_reset_before_filter=True, pose_per_clip=True,
                            model_config='fixture', clips=clips if index < 2 else clips[::-1])
                paths[index].write_text(json.dumps(data))
            command = [sys.executable, ROOT / 'selection-analysis.py',
                       '--corrected', *paths[:2], '--reverse', *paths[2:]]
            subprocess.run(command, check=True, capture_output=True)
            data['clips'][0]['rows'][0]['pose'] = True
            paths[3].write_text(json.dumps(data))
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Clip order changed decisions', result.stderr)


if __name__ == '__main__':
    unittest.main()

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import batch
from check_export import check_small_pip


class PipTiming(unittest.TestCase):
    def check(self, info):
        issues = []
        result = check_small_pip(info, 20, 1080, 1920, issues)
        return result, issues

    def test_legacy_and_no_pip(self):
        self.assertEqual(self.check({}), (None, []))
        result, issues = self.check({'small_pip_intervals': [], 'small_pip_positions': []})
        self.assertEqual(result['durations_s'], [])
        self.assertEqual(issues, [])

    def test_duration_boundaries(self):
        result, issues = self.check({'small_pip_intervals': [[0, 3], [4, 9], [10, 15.32]]})
        self.assertEqual(result['durations_s'], [3, 5, 5.32])
        self.assertEqual(result['over_5s'], [[10, 15.32]])
        self.assertEqual(issues, [])

    def test_background_changes_and_short_shot(self):
        result, issues = self.check({'small_pip_intervals': [[0, 2], [2, 4], [6, 8.96]],
                                     'small_pip_positions': [[250, 510]] * 3})
        self.assertEqual(result['durations_s'], [4, 2.96])
        self.assertEqual(result['under_3s'], [[6, 8.96]])
        self.assertEqual(issues, ['small PiP under 3s'])

    def test_invalid_timeline_and_centers(self):
        for spans in ([[4, 3]], [[0, 5], [4, 8]], [[17, 21]], [[0, float('nan')]], [None]):
            with self.subTest(spans=spans):
                self.assertTrue(self.check({'small_pip_intervals': spans})[1])
        for centers in ([], [[1080, 500]], [[250, -1]], [['x', 120]]):
            with self.subTest(centers=centers):
                self.assertTrue(self.check({'small_pip_intervals': [[0, 4]],
                                            'small_pip_positions': centers})[1])


class PipDispatch(unittest.TestCase):
    def command(self, *args):
        return json.loads(subprocess.check_output([sys.executable, '-B', SCRIPTS / 'batch.py', *args]))

    def test_preview_reserve_resume_and_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i in range(8):
                (root / f'{i}.mp4').write_bytes(b'x')
            lanes = root / 'lanes.json'
            lanes.write_text(json.dumps({'0.mp4': '按指定位置构图'}), encoding='utf-8')
            args = ('plan', root, '--all', '--parallel', '8', '--lanes', lanes, '--brief', '保留原声')
            preview = self.command(*args)
            plan = self.command(*args, '--commit', 'sample')
            resumed = self.command(*args, '--commit', 'sample')
            regions = [row['pip_region'] for row in preview['jobs']]
            self.assertEqual(len(set(regions[:6])), 6)
            self.assertTrue(all(a != b for a, b in zip(regions, regions[1:])))
            for result in (plan, resumed):
                self.assertEqual(regions, [row['pip_region'] for row in result['jobs']])
            jobs = self.command('take', plan['manifest'])['launch']
            self.assertEqual(len(jobs), 8)
            for region, job in zip(regions, jobs):
                self.assertIn(region, job['prompt'])
                self.assertIn('3–5 秒', job['prompt'])
            first = batch.data(jobs[0]['job'])
            self.assertEqual(first['lane'], '按指定位置构图')
            self.assertEqual(first['brief'], '保留原声')
            first.pop('pip_region')
            self.assertIn('画面留白处', batch.worker_prompt(first))


if __name__ == '__main__':
    unittest.main()

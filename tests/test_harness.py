"""Check orchestration guarantees without building the site in each test."""
import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('harness', Path(__file__).resolve().parents[1] / 'scripts/harness.py')
harness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(harness)


class HarnessTests(unittest.TestCase):
    def test_check_builds_and_validates_same_temporary_directory(self):
        with patch.object(harness, 'doctor'), patch.object(harness, 'run') as run:
            harness.check()
        calls = [call.args for call in run.call_args_list]
        output = calls[2][-1]
        self.assertEqual(calls[2][1:4], ('-m', 'mkdocs', 'build'))
        self.assertEqual(calls[3][-2:], ('--site-dir', output))
        self.assertFalse(Path(output).exists())
        self.assertNotEqual(Path(output), harness.ROOT / 'site')

    def test_failed_step_stops_pipeline_and_returns_failure(self):
        with patch.object(harness, 'doctor'), patch.object(harness, 'run', side_effect=subprocess.CalledProcessError(2, 'test')) as run:
            self.assertEqual(harness.main(['check']), 1)
        self.assertEqual(run.call_count, 1)

    def test_wrong_python_is_rejected(self):
        with patch.object(harness.sys, 'version_info', (3, 12)):
            with self.assertRaisesRegex(RuntimeError, 'Python 3.13 required'):
                harness.doctor()

    def test_dependency_drift_is_rejected(self):
        with patch.object(harness.sys, 'version_info', (3, 13)), patch.object(harness, 'version', return_value='0.0'):
            with self.assertRaisesRegex(RuntimeError, 'expected'):
                harness.doctor()

import subprocess
import unittest
from unittest.mock import patch
import refresh_watch


class PublicationRetryTests(unittest.TestCase):
    def publish_with_failures(self, failures):
        pushes = []
        commands = []
        def run(command):
            commands.append(command)
            if command[:2] == ['git', 'push']:
                pushes.append(command)
                if len(pushes) <= failures:
                    raise subprocess.CalledProcessError(1, command)
        with patch.object(refresh_watch, 'run', side_effect=run), patch.object(refresh_watch, 'compress_ledger') as compress, patch.object(refresh_watch.subprocess, 'run') as diff, patch.object(refresh_watch.time, 'sleep') as sleep:
            diff.return_value.returncode = 1
            if failures >= 3:
                with self.assertRaises(subprocess.CalledProcessError):
                    refresh_watch.publish()
            else:
                refresh_watch.publish()
            compress.assert_called_once_with()
            staged=next(command for command in commands if command[:2]==['git','add'])
            self.assertIn('multisport/ledger.json.gz',staged)
            self.assertNotIn('multisport/ledger.json',staged)
            self.assertIn(['git','rm','--cached','--ignore-unmatch','multisport/ledger.json'],commands)
            self.assertEqual(len(pushes), min(failures + 1, 3))
            self.assertEqual(sleep.call_count, min(failures, 2))

    def test_transient_push_recovers(self):
        self.publish_with_failures(1)

    def test_persistent_failure_stops_after_three_attempts(self):
        self.publish_with_failures(3)

if __name__=='__main__':unittest.main()

"""Check first-use install boundaries and preservation of an existing skill."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


class InstallationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='annual-install-test-')
        self.base = Path(self.temp.name)
        self.repo = self.base/'repo'
        shutil.copytree(ROOT/'annual-footprints', self.repo/'annual-footprints', ignore=shutil.ignore_patterns('__pycache__'))
        (self.repo/'tools').mkdir()
        shutil.copy2(ROOT/'tools/install.py', self.repo/'tools/install.py')

    def tearDown(self):
        self.temp.cleanup()

    def install(self, target, *args):
        return subprocess.run([sys.executable, str(self.repo/'tools/install.py'), '--target', str(target), *args],
                              cwd=str(self.base), capture_output=True, text=True)

    def test_install_refuse_overwrite_and_preserve_backup(self):
        target = self.base/'host-skills'
        self.assertEqual(self.install(target).returncode, 0)
        marker = target/'annual-footprints/local-note.txt'
        marker.write_text('keep this previous version')
        self.assertNotEqual(self.install(target).returncode, 0)
        self.assertEqual(marker.read_text(), 'keep this previous version')
        self.assertEqual(self.install(target, '--replace').returncode, 0)
        backups = list((target/'.backups').glob('annual-footprints-*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0]/'local-note.txt').read_text(), 'keep this previous version')
        self.assertFalse(marker.exists())

    def test_overlapping_targets_leave_source_intact(self):
        for target in [self.repo, self.repo/'annual-footprints/nested']:
            with self.subTest(target=target):
                result = self.install(target, '--replace')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('overlaps', result.stderr)
                self.assertTrue((self.repo/'annual-footprints/SKILL.md').is_file())
        self.assertFalse((self.repo/'annual-footprints/nested').exists())

    def test_symlink_to_source_is_not_moved(self):
        target = self.base/'host'
        target.mkdir()
        (target/'annual-footprints').symlink_to(self.repo/'annual-footprints', target_is_directory=True)
        self.assertNotEqual(self.install(target, '--replace').returncode, 0)
        self.assertTrue((target/'annual-footprints').is_symlink())
        self.assertTrue((self.repo/'annual-footprints/SKILL.md').is_file())


if __name__ == '__main__':
    unittest.main()

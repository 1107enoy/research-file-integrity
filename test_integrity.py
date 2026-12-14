import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from integrity import main, scan, compare


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / 'data'
        self.root.mkdir()
        self.manifest = self.base / 'manifest.json'
        (self.root / 'a.txt').write_bytes(b'abc')

    def cli(self, command, manifest=None):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main([command, str(self.root), str(manifest or self.manifest)])

    def test_digest(self):
        self.assertEqual(scan(self.root), {'a.txt': hashlib.sha256(b'abc').hexdigest()})

    def test_unchanged(self):
        self.assertEqual(self.cli('snapshot'), 0)
        self.assertEqual(self.cli('verify'), 0)

    def test_changed(self):
        self.assertEqual(self.cli('snapshot'), 0)
        (self.root / 'a.txt').write_bytes(b'def')
        self.assertEqual(self.cli('verify'), 1)

    def test_added_removed_modified(self):
        self.assertEqual(compare({'a':'1','b':'2'}, {'b':'3','c':'4'}), {'added':['c'],'removed':['a'],'modified':['b']})

    def test_nested_unicode(self):
        folder = self.root / '実験'
        folder.mkdir()
        (folder / '結果.csv').write_bytes(b'x')
        self.assertIn('実験/結果.csv', scan(self.root))

    def test_no_overwrite(self):
        self.assertEqual(self.cli('snapshot'), 0)
        before = self.manifest.read_bytes()
        self.assertEqual(self.cli('snapshot'), 2)
        self.assertEqual(before, self.manifest.read_bytes())

    def test_inside_root_rejected(self):
        self.assertEqual(self.cli('snapshot', self.root / 'manifest.json'), 2)

    def test_invalid_manifest(self):
        self.manifest.write_text('{}')
        self.assertEqual(self.cli('verify'), 2)

    def test_empty_directory(self):
        (self.root / 'a.txt').unlink()
        self.assertEqual(scan(self.root), {})

    def test_symlink_rejected(self):
        try:
            (self.root / 'link').symlink_to(self.root / 'a.txt')
        except OSError:
            self.skipTest('Symlinks unavailable')
        with self.assertRaises(ValueError):
            scan(self.root)

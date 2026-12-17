import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from dirtree.cli import main
from dirtree.scanner import Entry, format_tree, scan
from dirtree.store import load_latest, save_scan


class TreeFixture(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / 'src').mkdir()
        (self.root / 'src' / 'app.py').write_text('hi', encoding='utf-8')
        (self.root / 'src' / 'data.txt').write_text('x' * 32, encoding='utf-8')
        (self.root / '.git').mkdir()
        (self.root / '.git' / 'config').write_text('[core]', encoding='utf-8')
        (self.root / 'node_modules').mkdir()
        (self.root / 'node_modules' / 'pkg.js').write_text('x', encoding='utf-8')
        (self.root / 'README.md').write_text('hello', encoding='utf-8')

    def tearDown(self) -> None:
        self.temp.cleanup()


class ScanTests(TreeFixture):
    def test_depth_and_ignore(self) -> None:
        entries = scan(self.root, depth=2, ignore=('.git', 'node_modules'))
        paths = [entry.path for entry in entries]
        self.assertIn('src', paths)
        self.assertIn('src/app.py', paths)
        self.assertNotIn('.git', paths)
        self.assertNotIn('node_modules', paths)
        self.assertTrue(next(item for item in entries if item.path == 'src').is_dir)

    def test_max_size_filters_files(self) -> None:
        entries = scan(
            self.root,
            depth=2,
            max_size=10,
            ignore=('.git', 'node_modules'),
        )
        paths = [entry.path for entry in entries]
        self.assertIn('src/app.py', paths)
        self.assertNotIn('src/data.txt', paths)

    def test_zero_max_size_keeps_empty_files(self) -> None:
        (self.root / 'empty.txt').write_text('', encoding='utf-8')
        entries = scan(
            self.root,
            depth=2,
            max_size=0,
            ignore=('.git', 'node_modules'),
        )
        paths = [entry.path for entry in entries]
        self.assertIn('empty.txt', paths)
        self.assertNotIn('src/app.py', paths)

    def test_format_tree(self) -> None:
        entries = [Entry('src', True, 0), Entry('src/app.py', False, 9)]
        output = format_tree(self.root, entries)
        self.assertIn('src/', output)
        self.assertIn('app.py', output)


class StoreTests(TreeFixture):
    def test_round_trip(self) -> None:
        db = self.root / 'cache.sqlite3'
        patterns = ('.git', 'node_modules')
        entries = scan(self.root, depth=2, ignore=patterns)
        scan_id = save_scan(db, self.root, 2, None, patterns, entries)
        self.assertGreater(scan_id, 0)
        loaded = load_latest(db, self.root, 2, None, patterns)
        self.assertIsNotNone(loaded)
        self.assertEqual([item.path for item in loaded], [item.path for item in entries])

    def test_missing_cache_returns_none(self) -> None:
        db = self.root / 'absent.sqlite3'
        self.assertIsNone(load_latest(db, self.root, 2, None, ()))


class CliTests(TreeFixture):
    def test_main_prints_tree(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            code = main([str(self.root), '--depth', '1', '--ignore', '.git,node_modules'])
        self.assertEqual(code, 0)
        self.assertIn('src/', out.getvalue())
        self.assertNotIn('node_modules', out.getvalue())

    def test_bad_root_exits_two(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            code = main([str(self.root / 'missing')])
        self.assertEqual(code, 2)
        self.assertIn('not a directory', err.getvalue())

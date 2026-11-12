import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

UI = str(Path(__file__).resolve().parent.parent / "ui")
if UI not in sys.path:
    sys.path.insert(0, UI)

from backend import write_xdebug_launch_json, _strip_jsonc  # noqa: E402


class TestLaunchJson(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.file = self.dir / ".vscode" / "launch.json"

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_creates_when_missing(self):
        r = write_xdebug_launch_json(str(self.dir))
        self.assertTrue(r["ok"] and r["created"])
        cfg = json.loads(self.file.read_text())["configurations"][0]
        self.assertEqual((cfg["type"], cfg["port"]), ("php", 9003))

    def test_merges_into_commented_file_and_keeps_backup(self):
        self.file.parent.mkdir()
        original = '{\n  // comment with "quotes" and // slashes\n  "version": "0.2.0",\n  "configurations": [\n    {"name": "Node", "type": "node", "request": "launch", "url": "http://x//y"},\n  ]\n}\n'
        self.file.write_text(original)
        r = write_xdebug_launch_json(str(self.dir))
        self.assertTrue(r["ok"])
        data = json.loads(self.file.read_text())
        self.assertEqual([c["type"] for c in data["configurations"]], ["php", "node"])
        self.assertEqual(data["configurations"][1]["url"], "http://x//y")
        self.assertEqual(Path(r["backup"]).read_text(), original)

    def test_idempotent(self):
        write_xdebug_launch_json(str(self.dir))
        r = write_xdebug_launch_json(str(self.dir))
        self.assertIn("already", r["message"])
        self.assertEqual(len(json.loads(self.file.read_text())["configurations"]), 1)

    def test_unparseable_file_is_left_alone(self):
        self.file.parent.mkdir()
        self.file.write_text("{ not json")
        r = write_xdebug_launch_json(str(self.dir))
        self.assertFalse(r["ok"])
        self.assertEqual(self.file.read_text(), "{ not json")

    def test_strip_jsonc_keeps_strings(self):
        self.assertEqual(json.loads(_strip_jsonc('{"a": "// not a comment", /* c */ "b": [1,],}')), {"a": "// not a comment", "b": [1]})


if __name__ == "__main__":
    unittest.main()

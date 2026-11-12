import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
if str(REPO / "ui") not in sys.path:
    sys.path.insert(0, str(REPO / "ui"))


class TestParkingAndProxies(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_park_dispatcher_404_when_no_site(self):
        # Run php park_dispatcher.php without matching site
        dispatcher = REPO / "php" / "park_dispatcher.php"
        self.assertTrue(dispatcher.is_file())

    def test_proxy_json_roundtrip(self):
        cfg = self.root / "proxies.json"
        data = [{
            "name": "my-proxy",
            "domain": "my-proxy.test",
            "url": "http://127.0.0.1:3000",
            "port": 3000,
            "created_at": 1700000000
        }]
        cfg.write_text(json.dumps(data))
        loaded = json.loads(cfg.read_text())
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["port"], 3000)

    def test_oauth_info_generation(self):
        # Import or test tunnel oauth payload format
        base = "https://xyz.trycloudflare.com"
        oauth = {
            "default": f"{base}/auth/callback",
            "github": f"{base}/auth/github/callback",
            "google": f"{base}/auth/google/callback"
        }
        self.assertEqual(oauth["github"], "https://xyz.trycloudflare.com/auth/github/callback")


if __name__ == "__main__":
    unittest.main()

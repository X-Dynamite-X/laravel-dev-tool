import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ui"))

import webhooks


class TestWebhooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.site_path = Path(self.tmp.name)
        self.cache_dir = self.site_path / "storage" / "framework" / "cache"
        self.wh_dir = self.cache_dir / "laravel-dev-webhooks"
        self.wh_dir.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_list_and_get_webhooks(self):
        wh_data = {
            "id": "whk-100",
            "time": 1700000000,
            "created_at": "2026-11-09 20:00:00",
            "method": "POST",
            "uri": "/stripe/webhook",
            "status": 200,
            "duration_ms": 50.5,
            "headers": {"Content-Type": "application/json", "Stripe-Signature": "t=123,v1=abc"},
            "body": '{"event":"charge.succeeded"}',
        }
        wh_file = self.wh_dir / "1700000000-whk-100.json"
        wh_file.write_text(json.dumps(wh_data), encoding="utf-8")

        items = webhooks.list_webhooks(self.site_path)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], "whk-100")
        self.assertEqual(items[0]["method"], "POST")
        self.assertEqual(items[0]["uri"], "/stripe/webhook")

        single = webhooks.get_webhook(self.site_path, "whk-100")
        self.assertIsNotNone(single)
        self.assertEqual(single["id"], "whk-100")
        self.assertEqual(single["headers"]["Stripe-Signature"], "t=123,v1=abc")

    def test_clear_webhooks(self):
        (self.wh_dir / "a.json").write_text("{}", encoding="utf-8")
        (self.wh_dir / "b.json").write_text("{}", encoding="utf-8")
        self.assertEqual(len(list(self.wh_dir.glob("*.json"))), 2)

        webhooks.clear_webhooks(self.site_path)
        self.assertEqual(len(list(self.wh_dir.glob("*.json"))), 0)

    def test_patterns_get_and_save(self):
        defaults = webhooks.get_patterns(self.site_path)
        self.assertIn("stripe/*", defaults)

        webhooks.save_patterns(self.site_path, ["custom/webhook/*", "api/pay/*"])
        custom = webhooks.get_patterns(self.site_path)
        self.assertEqual(custom, ["custom/webhook/*", "api/pay/*"])

    def test_export_curl(self):
        wh_data = {
            "method": "POST",
            "uri": "/api/webhook",
            "headers": {
                "Content-Type": "application/json",
                "Host": "evil.com",  # Should be filtered out
                "X-Hub-Signature-256": "sha256=abcdef",
            },
            "body": '{"ref":"refs/heads/main"}',
        }
        cmd = webhooks.export_curl(wh_data, "https://my-app.test")
        self.assertIn("curl -X POST", cmd)
        self.assertIn("https://my-app.test/api/webhook", cmd)
        self.assertIn("X-Hub-Signature-256: sha256=abcdef", cmd)
        self.assertNotIn("Host: evil.com", cmd)
        self.assertIn("--data-raw '{\"ref\":\"refs/heads/main\"}'", cmd)

    @patch("urllib.request.urlopen")
    def test_replay_webhook(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.headers = {"Content-Type": "application/json"}
        mock_resp.read.return_value = b'{"status":"ok"}'
        mock_resp.__enter__.return_value = mock_resp
        mock_urlopen.return_value = mock_resp

        wh_data = {
            "method": "POST",
            "uri": "/webhooks/receive",
            "headers": {"Content-Type": "application/json", "Authorization": "Bearer 123"},
            "body": '{"foo":"bar"}',
        }
        res = webhooks.replay_webhook("http://local.test", wh_data)
        self.assertEqual(res["status"], 200)
        self.assertEqual(res["body"], '{"status":"ok"}')
        self.assertIsNone(res["error"])


if __name__ == "__main__":
    unittest.main()

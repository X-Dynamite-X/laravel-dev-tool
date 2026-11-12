import unittest
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ui"))

import laravel_dev


class TestLogParser(unittest.TestCase):
    def test_parse_empty_or_missing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            res = laravel_dev.parse_laravel_logs(tmpdir, "laravel.log")
            self.assertFalse(res["exists"])
            self.assertEqual(res["stats"]["errors"], 0)
            self.assertEqual(len(res["entries"]), 0)

    def test_parse_structured_entries(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = Path(tmpdir) / "storage" / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file = log_dir / "laravel.log"

            content = (
                "[2026-11-09 20:00:00] local.INFO: Application booted successfully\n"
                "[2026-11-09 20:01:00] local.WARNING: Deprecated function called in helper.php\n"
                "[2026-11-09 20:02:00] local.ERROR: Call to undefined method App\\User::missingMethod()\n"
                "#0 /var/www/app/Http/Controllers/HomeController.php(42): App\\User->missingMethod()\n"
                "#1 {main}\n"
            )
            log_file.write_text(content, encoding="utf-8")

            res = laravel_dev.parse_laravel_logs(tmpdir, "laravel.log")
            self.assertTrue(res["exists"])
            self.assertEqual(len(res["entries"]), 3)
            self.assertEqual(res["stats"]["errors"], 1)
            self.assertEqual(res["stats"]["warnings"], 1)
            self.assertEqual(res["stats"]["info"], 1)

            # Check that the error entry contains the stack trace
            error_entry = next(e for e in res["entries"] if e["level"] == "ERROR")
            self.assertIn("Call to undefined method", error_entry["message"])
            self.assertIn("HomeController.php(42)", error_entry.get("trace", ""))


if __name__ == "__main__":
    unittest.main()

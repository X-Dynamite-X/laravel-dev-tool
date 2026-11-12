"""tests/test_site_services.py - Unit tests for category-based per-site service manager."""

import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "ui"))

import agent_cli
import site_services


class TestSiteServices(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp(prefix="ld-site-services-test-")
        self.root = Path(self.tmpdir)
        self.env_file = self.root / ".env"
        self.env_file.write_text(
            "APP_NAME=Laravel\n"
            "APP_ENV=local\n"
            "DB_CONNECTION=sqlite\n"
            "DB_DATABASE=/var/db/app.sqlite\n"
            "QUEUE_CONNECTION=sync\n"
            "CACHE_STORE=file\n"
            "BROADCAST_CONNECTION=log\n"
            "MAIL_MAILER=log\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_get_site_services(self):
        data = site_services.get_site_services(str(self.root))
        self.assertEqual(data["database"]["current"], "sqlite")
        self.assertEqual(data["queue"]["current"], "sync")
        self.assertEqual(data["cache"]["current"], "file")
        self.assertEqual(data["broadcasting"]["current"], "log")
        self.assertEqual(data["mail"]["current"], "log")
        self.assertFalse(data["database"]["is_managed"])

    def test_set_database_sqlite_creates_file(self):
        res = site_services.set_site_service(str(self.root), "database", "sqlite")
        self.assertTrue(res["ok"])
        sqlite_file = self.root / "database" / "database.sqlite"
        self.assertTrue(sqlite_file.is_file())

        text = self.env_file.read_text(encoding="utf-8")
        self.assertIn("DB_CONNECTION=sqlite", text)
        self.assertIn("DB_DATABASE=database/database.sqlite", text)

    def test_set_database_mysql_and_custom_name(self):
        res = site_services.set_site_service(str(self.root), "database", "mysql", database_name="my_shop_db")
        self.assertTrue(res["ok"])
        text = self.env_file.read_text(encoding="utf-8")
        self.assertIn("DB_CONNECTION=mysql", text)
        self.assertIn("DB_HOST=127.0.0.1", text)
        self.assertIn("DB_PORT=3306", text)
        self.assertIn("DB_DATABASE=my_shop_db", text)

    def test_backup_and_unmanaged_restore(self):
        # 1. Modify queue to redis
        res1 = site_services.set_site_service(str(self.root), "queue", "redis")
        self.assertTrue(res1["ok"])
        text1 = self.env_file.read_text(encoding="utf-8")
        self.assertIn("QUEUE_CONNECTION=redis", text1)

        # Verify backup file exists
        bak_file = self.root / ".env.laravel-dev-services.bak"
        self.assertTrue(bak_file.is_file())
        bak_data = json.loads(bak_file.read_text(encoding="utf-8"))
        self.assertIn("queue", bak_data)
        self.assertEqual(bak_data["queue"]["QUEUE_CONNECTION"], "sync")

        # 2. Switch queue to unmanaged -> restores "sync"
        res2 = site_services.set_site_service(str(self.root), "queue", "unmanaged")
        self.assertTrue(res2["ok"])
        text2 = self.env_file.read_text(encoding="utf-8")
        self.assertIn("QUEUE_CONNECTION=sync", text2)

    def test_invalid_category_or_option_raises(self):
        with self.assertRaises(ValueError):
            site_services.set_site_service(str(self.root), "unknown_cat", "sqlite")

        with self.assertRaises(ValueError):
            site_services.set_site_service(str(self.root), "database", "unknown_db_driver")

    def test_agent_cli_site_services(self):
        # Mock sites.find_site and list_sites
        site_mock = {"name": "testsite", "path": str(self.root)}
        out = io.StringIO()
        err = io.StringIO()

        with mock.patch("agent_cli.resolve_site", return_value=site_mock):
            with redirect_stdout(out), redirect_stderr(err):
                code = agent_cli.main(["site:services", "cache", "redis", "--json"])
            self.assertEqual(code, 0)
            res = json.loads(out.getvalue())
            self.assertTrue(res["ok"])
            self.assertEqual(res["category"], "cache")
            self.assertEqual(res["option"], "redis")

            # Check .env was updated
            text = self.env_file.read_text(encoding="utf-8")
            self.assertIn("CACHE_STORE=redis", text)


if __name__ == "__main__":
    unittest.main()

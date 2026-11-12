import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "ui") not in sys.path:
    sys.path.insert(0, str(REPO / "ui"))

from ui import sites, agent_cli, site_services


class TestServices(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.site_dir = self.tmp / "myshop"
        self.site_dir.mkdir()
        (self.site_dir / ".env").write_text("APP_NAME=MyShop\nAPP_URL=http://myshop.test\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    @patch("ui.sites.find_site")
    def test_apply_service_mongodb(self, mock_find):
        mock_find.return_value = {"name": "myshop", "path": str(self.site_dir)}
        sites.apply_service_to_site("myshop", "mongodb")
        env_content = (self.site_dir / ".env").read_text()
        self.assertIn("DB_CONNECTION=mongodb", env_content)
        self.assertIn("MONGODB_URI=mongodb://127.0.0.1:27017", env_content)

    @patch("ui.sites.find_site")
    def test_apply_service_rustfs(self, mock_find):
        mock_find.return_value = {"name": "myshop", "path": str(self.site_dir)}
        sites.apply_service_to_site("myshop", "rustfs")
        env_content = (self.site_dir / ".env").read_text()
        self.assertIn("FILESYSTEM_DISK=s3", env_content)
        self.assertIn("AWS_ENDPOINT=http://127.0.0.1:9878", env_content)

    def test_build_action_service_install_new_services(self):
        task_mongo = sites.build_action("service-install", {"name": "mongodb"})
        self.assertIn("Install mongodb", task_mongo["title"])
        self.assertEqual(task_mongo["steps"][0][1], [str(sites.CLI), "service-install", "mongodb"])

        task_rustfs = sites.build_action("service-install", {"name": "rustfs"})
        self.assertIn("Install rustfs", task_rustfs["title"])
        self.assertEqual(task_rustfs["steps"][0][1], [str(sites.CLI), "service-install", "rustfs"])

        task_pgvector = sites.build_action("service-install", {"name": "pgvector"})
        self.assertIn("Install pgvector", task_pgvector["title"])
        self.assertEqual(task_pgvector["steps"][0][1], [str(sites.CLI), "service-install", "pgvector"])

        task_postgis = sites.build_action("service-install", {"name": "postgis"})
        self.assertIn("Install postgis", task_postgis["title"])
        self.assertEqual(task_postgis["steps"][0][1], [str(sites.CLI), "service-install", "postgis"])

    def test_build_action_service_instance_clone(self):
        task_clone = sites.build_action("service-instance-clone", {
            "type": "postgresql",
            "source_name": "primary",
            "target_name": "replica",
            "port": 5434,
        })
        self.assertIn("Clone Service Instance postgresql:primary -> replica", task_clone["title"])
        self.assertEqual(task_clone["steps"][0][1], [str(sites.CLI), "instance", "clone", "postgresql", "primary", "replica", "5434"])

    def test_tableplus_url_generation(self):
        url = agent_cli.tableplus_url({
            "driver": "mysql",
            "host": "127.0.0.1",
            "port": "3306",
            "user": "root",
            "password": "secret",
            "database": "my_db",
        })
        self.assertIn("tableplus://?driver=mysql", url)
        self.assertIn("user=root", url)
        self.assertIn("password=secret", url)
        self.assertIn("database=my_db", url)

        pg_url = agent_cli.tableplus_url({
            "driver": "pgsql",
            "host": "127.0.0.1",
            "port": "5432",
            "user": "postgres",
            "password": "",
            "database": "analytics",
        })
        self.assertIn("tableplus://?driver=postgres", pg_url)
        self.assertIn("database=analytics", pg_url)

    def test_site_services_mongodb_option(self):
        opts = site_services.CATEGORY_OPTIONS.get("database", {})
        self.assertIn("mongodb", opts)
        self.assertEqual(opts["mongodb"]["env"]["DB_CONNECTION"], "mongodb")


if __name__ == "__main__":
    unittest.main()

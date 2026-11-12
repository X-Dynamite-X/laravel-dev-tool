import unittest
from unittest.mock import MagicMock
from pathlib import Path
import sys

# Ensure ui is in path
UI_DIR = Path(__file__).resolve().parent.parent / "ui"
if str(UI_DIR) not in sys.path:
    sys.path.insert(0, str(UI_DIR))

import forge


class TestForge(unittest.TestCase):
    def setUp(self):
        self.mock_remote = MagicMock()
        self.mock_remote.get.return_value = {
            "id": "srv123",
            "name": "Production VPS",
            "host": "192.168.1.100",
            "user": "root",
        }
        self.mock_remote.sudo_prefix.return_value = ("", None)
        self.mock_remote.command.side_effect = lambda s, script, *args, login=False: [
            "ssh", s["host"], script, *[str(a) for a in args]
        ]
        self.mock_remote.env.return_value = {"TEST": "1"}

    def test_validation(self):
        self.assertEqual(forge.validate_domain("example.com"), "example.com")
        self.assertEqual(forge.validate_domain("sub.app.io"), "sub.app.io")
        self.assertEqual(forge.validate_domain("my-domain123.co.uk"), "my-domain123.co.uk")

        with self.assertRaises(ValueError):
            forge.validate_domain("invalid")

        with self.assertRaises(ValueError):
            forge.validate_domain("has space.com")

        with self.assertRaises(ValueError):
            forge.validate_domain("-invalid.com")

        self.assertEqual(forge.validate_php_version("8.3"), "8.3")
        self.assertEqual(forge.validate_php_version("8.4"), "8.4")
        with self.assertRaises(ValueError):
            forge.validate_php_version("8.x")

        self.assertEqual(forge.validate_ident("valid_db_123", "db"), "valid_db_123")
        with self.assertRaises(ValueError):
            forge.validate_ident("drop; table", "db")

    def test_provision_task(self):
        title, argv, env, data = forge.build_forge_task(
            self.mock_remote, "forge-provision", {"server": "srv123"}
        )
        self.assertIn("Provision Server", title)
        self.assertIn("Production VPS", title)
        self.assertTrue(any("bash -s" in str(a) for a in argv))
        self.assertIn(b"Server Provisioning", data)

    def test_site_create_task(self):
        title, argv, env, data = forge.build_forge_task(
            self.mock_remote,
            "forge-site-create",
            {
                "server": "srv123",
                "domain": "api.example.com",
                "php": "8.4",
                "db_engine": "mysql",
                "db_name": "api_prod",
            },
        )
        self.assertIn("Create Site api.example.com", title)
        cmd_str = " ".join(argv)
        self.assertIn("api.example.com", cmd_str)
        self.assertIn("8.4", cmd_str)
        self.assertIn("api_prod", cmd_str)
        self.assertIn(b"create_site.sh", data)

    def test_atomic_deploy_task(self):
        title, argv, env, data = forge.build_forge_task(
            self.mock_remote,
            "forge-deploy",
            {
                "server": "srv123",
                "path": "/var/www/example.com",
                "repo_url": "git@github.com:owner/repo.git",
                "branch": "main",
                "php": "8.3",
            },
        )
        self.assertIn("Atomic Deploy example.com", title)
        cmd_str = " ".join(argv)
        self.assertIn("/var/www/example.com", cmd_str)
        self.assertIn("git@github.com:owner/repo.git", cmd_str)
        self.assertIn("main", cmd_str)
        self.assertIn(b"deploy_atomic.sh", data)

    def test_atomic_deploy_missing_repo(self):
        with self.assertRaises(ValueError):
            forge.build_forge_task(
                self.mock_remote,
                "forge-deploy",
                {
                    "server": "srv123",
                    "path": "/var/www/example.com",
                    "repo_url": "",
                },
            )

    def test_rollback_task(self):
        title, argv, env, data = forge.build_forge_task(
            self.mock_remote,
            "forge-rollback",
            {
                "server": "srv123",
                "path": "/var/www/example.com",
                "release": "20261110000000",
                "php": "8.3",
            },
        )
        self.assertIn("Rollback example.com", title)
        self.assertIn("20261110000000", argv)

    def test_ssl_task(self):
        title, argv, env, data = forge.build_forge_task(
            self.mock_remote,
            "forge-ssl",
            {
                "server": "srv123",
                "domain": "shop.example.com",
                "email": "admin@example.com",
            },
        )
        self.assertIn("Issue SSL for shop.example.com", title)
        cmd_str = " ".join(argv)
        self.assertIn("certbot --nginx -d shop.example.com", cmd_str)
        self.assertIn("--email admin@example.com", cmd_str)

    def test_worker_task(self):
        title, argv, env, data = forge.build_forge_task(
            self.mock_remote,
            "forge-worker",
            {
                "server": "srv123",
                "path": "/var/www/shop.example.com",
                "queue": "emails,default",
                "numprocs": 4,
                "php": "8.3",
            },
        )
        self.assertIn("Configure Worker shop_example_com", title)
        cmd_str = " ".join(argv)
        self.assertIn("supervisorctl", cmd_str)
        self.assertIn("queue=emails,default", cmd_str)
        self.assertIn("numprocs=4", cmd_str)

    def test_cron_task(self):
        title, argv, env, data = forge.build_forge_task(
            self.mock_remote,
            "forge-cron",
            {
                "server": "srv123",
                "path": "/var/www/shop.example.com",
                "php": "8.3",
                "op": "enable",
            },
        )
        self.assertIn("Scheduler Enable shop.example.com", title)
        cmd_str = " ".join(argv)
        self.assertIn("schedule:run", cmd_str)

    def test_deploy_key_task(self):
        title, argv, env, data = forge.build_forge_task(
            self.mock_remote,
            "forge-deploy-key",
            {
                "server": "srv123",
                "domain": "shop.example.com",
            },
        )
        self.assertIn("Generate Deploy Key shop.example.com", title)
        cmd_str = " ".join(argv)
        self.assertIn("ssh-keygen", cmd_str)
        self.assertIn("Host gh-shop.example.com", cmd_str)

    def test_db_pull_task(self):
        title, argv, env, data = forge.build_forge_task(
            self.mock_remote,
            "forge-db-pull",
            {
                "server": "srv123",
                "path": "/var/www/shop.example.com",
                "local_site": "local-shop",
                "exclude": "sessions,jobs",
            },
        )
        self.assertIn("DB Pull shop.example.com -> local-shop", title)
        cmd_str = " ".join(argv)
        self.assertIn("/var/www/shop.example.com", cmd_str)
        self.assertIn("sessions,jobs", cmd_str)
        self.assertIn(b"db_dump.sh", data)


if __name__ == "__main__":
    unittest.main()

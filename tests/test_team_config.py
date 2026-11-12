import unittest
import tempfile
import os
import shutil
from ui.team_config import (
    load_team_config,
    inspect_team_config,
    export_team_config,
    detect_services_from_env,
    generate_laravel_dev_yml,
    _parse_yaml_fallback
)
from pathlib import Path
from unittest.mock import patch
from ui.agent_cli import cmd_init


class TestTeamConfig(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_parse_yaml_fallback(self):
        sample = """
        # Herd team config
        version: 1
        php: "8.3"
        node: 20
        services:
          mysql: true
          redis: false
        """
        data = _parse_yaml_fallback(sample)
        self.assertEqual(data.get("php"), "8.3")
        self.assertEqual(data.get("node"), 20)
        self.assertIn("services", data)
        self.assertTrue(data["services"].get("mysql"))
        self.assertFalse(data["services"].get("redis"))

    def test_load_and_export_team_config(self):
        settings = {
            "php": "8.4",
            "node": "22",
            "services": {"mysql": True, "redis": True}
        }
        exported_path = export_team_config(self.test_dir, settings, "herd.yml")
        self.assertTrue(os.path.isfile(exported_path))

        loaded = load_team_config(self.test_dir)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.get("php"), "8.4")
        self.assertEqual(str(loaded.get("node")), "22")
        self.assertTrue(loaded.get("services", {}).get("mysql"))

    def test_inspect_team_config_mismatch(self):
        settings = {
            "php": "8.4",
            "node": "20",
            "services": {"mysql": True, "redis": True}
        }
        export_team_config(self.test_dir, settings, "herd.yml")

        # Current env has PHP 8.2 and redis stopped
        current_env = {
            "php": "8.2",
            "node": "20.10.0",
            "services": {"mysql": True, "redis": False}
        }

        result = inspect_team_config(self.test_dir, current_env)
        self.assertTrue(result["has_config"])
        self.assertFalse(result["matches"])
        diff_components = [d["component"] for d in result["differences"]]
        self.assertIn("php", diff_components)
        self.assertIn("service", diff_components)

    def test_detect_services_and_generate_laravel_dev_yml(self):
        proj = Path(self.test_dir)
        # Create .env.example with mysql, redis, mailpit
        (proj / ".env.example").write_text(
            "DB_CONNECTION=mysql\nDB_PORT=3306\nCACHE_STORE=redis\nMAIL_MAILER=mailpit\n"
        )
        (proj / "composer.json").write_text('{"require": {"php": "^8.4"}}')

        det = detect_services_from_env(proj)
        self.assertTrue((proj / ".env").is_file())
        self.assertEqual(det["php"], "8.4")
        self.assertIn("mysql", det["services"])
        self.assertIn("redis", det["services"])
        self.assertIn("mailpit", det["services"])

        yml_path = generate_laravel_dev_yml(proj, fresh=True)
        self.assertTrue(yml_path.is_file())
        content = yml_path.read_text()
        self.assertIn("version: 1", content)
        self.assertIn('php: "8.4"', content)
        self.assertIn("mysql:", content)
        self.assertIn("redis:", content)

    def test_cmd_init_cli(self):
        proj = Path(self.test_dir)
        (proj / ".env").write_text("DB_CONNECTION=pgsql\n")
        with patch("ui.agent_cli.resolve_site", return_value={"name": "test-app", "path": str(proj)}):
            exit_code = cmd_init([], {"json": True})
            self.assertEqual(exit_code, 0)
            self.assertTrue((proj / "laravel-dev.yml").is_file())


if __name__ == "__main__":
    unittest.main()

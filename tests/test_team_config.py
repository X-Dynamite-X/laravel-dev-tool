import unittest
import tempfile
import os
import shutil
from ui.team_config import (
    load_team_config,
    inspect_team_config,
    export_team_config,
    _parse_yaml_fallback
)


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


if __name__ == "__main__":
    unittest.main()

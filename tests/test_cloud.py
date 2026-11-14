import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

import ui.laravel_cloud as cloud
from ui.agent_cli import cmd_cloud


class TestLaravelCloud(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="ld_test_cloud_")
        self.project_path = Path(self.tmp_dir) / "my-cloud-app"
        self.project_path.mkdir(parents=True, exist_ok=True)
        (self.project_path / "composer.json").write_text('{"name": "test/app"}', encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_find_cloud_cli(self):
        with patch("shutil.which", return_value="/usr/local/bin/cloud"):
            with patch("os.access", return_value=True):
                self.assertEqual(cloud.find_cloud_cli(), "/usr/local/bin/cloud")

        with patch("shutil.which", return_value=None):
            with patch("pathlib.Path.is_file", return_value=False):
                self.assertIsNone(cloud.find_cloud_cli())

    def test_get_cloud_cli_status_not_installed(self):
        with patch("ui.laravel_cloud.find_cloud_cli", return_value=None):
            st = cloud.get_cloud_cli_status()
            self.assertFalse(st["installed"])
            self.assertIsNone(st["cli_path"])
            self.assertFalse(st["authenticated"])

    def test_get_cloud_cli_status_installed_and_authenticated(self):
        with patch("ui.laravel_cloud.find_cloud_cli", return_value="/bin/cloud"):
            with patch("subprocess.run") as mock_run:
                mock_run.side_effect = [
                    MagicMock(returncode=0, stdout="Laravel Cloud CLI 1.4.2\n"),
                    MagicMock(returncode=0, stdout="Logged in as dev@laravel.com (Team: Core)\n"),
                ]
                st = cloud.get_cloud_cli_status()
                self.assertTrue(st["installed"])
                self.assertEqual(st["version"], "1.4.2")
                self.assertTrue(st["authenticated"])
                self.assertEqual(st["user"], "dev@laravel.com")

    def test_get_project_cloud_status_unlinked(self):
        st = cloud.get_project_cloud_status(str(self.project_path))
        self.assertFalse(st["linked"])
        self.assertIsNone(st["app_name"])

    def test_link_and_get_project_cloud_status(self):
        res = cloud.link_project_cloud(str(self.project_path), "awesome-saas", environment="production")
        self.assertTrue(res["ok"])
        self.assertEqual(res["app_name"], "awesome-saas")
        self.assertEqual(res["url"], "https://awesome-saas.laravel.cloud")

        st = cloud.get_project_cloud_status(str(self.project_path))
        self.assertTrue(st["linked"])
        self.assertEqual(st["app_name"], "awesome-saas")
        self.assertEqual(st["environment"], "production")
        self.assertEqual(st["url"], "https://awesome-saas.laravel.cloud")

    def test_project_cloud_status_from_env(self):
        env_file = self.project_path / ".env"
        env_file.write_text("LARAVEL_CLOUD_APP=env-portal\nLARAVEL_CLOUD_URL=https://env-portal.laravel.cloud\n", encoding="utf-8")
        st = cloud.get_project_cloud_status(str(self.project_path))
        self.assertTrue(st["linked"])
        self.assertEqual(st["app_name"], "env-portal")
        self.assertEqual(st["url"], "https://env-portal.laravel.cloud")

    def test_deploy_project_cloud_missing_project(self):
        res = cloud.deploy_project_cloud("/non/existent/path")
        self.assertFalse(res["ok"])
        self.assertIn("does not exist", res["error"])

    def test_deploy_project_cloud_missing_composer(self):
        (self.project_path / "composer.json").unlink()
        res = cloud.deploy_project_cloud(str(self.project_path))
        self.assertFalse(res["ok"])
        self.assertEqual(res["stages"][0]["name"], "prepare")
        self.assertEqual(res["stages"][0]["status"], "failed")

    def fake_cli(self, exit_code=0, output="Deployed to https://my-app.laravel.cloud"):
        cli = Path(self.tmp_dir) / "cloud"
        cli.write_text(f"#!/bin/sh\necho '{output}'\nexit {exit_code}\n")
        cli.chmod(0o755)
        return str(cli)

    def test_deploy_without_cli_fails_instead_of_pretending(self):
        with patch("ui.laravel_cloud.find_cloud_cli", return_value=None):
            res = cloud.deploy_project_cloud(str(self.project_path), environment="production")
        self.assertFalse(res["ok"])
        self.assertIn("not installed", res["error"])
        self.assertEqual([s["status"] for s in res["stages"]], ["completed", "failed"])
        self.assertFalse((self.project_path / ".cloud" / "config.json").exists(), "no deployment is recorded")

    def test_deploy_reports_cli_failure(self):
        with patch("ui.laravel_cloud.find_cloud_cli", return_value=self.fake_cli(exit_code=3, output="boom")):
            res = cloud.deploy_project_cloud(str(self.project_path), environment="production")
        self.assertFalse(res["ok"])

    def test_deploy_project_cloud_pipeline_success(self):
        cloud.link_project_cloud(str(self.project_path), "my-app")
        with patch("ui.laravel_cloud.find_cloud_cli", return_value=self.fake_cli()):
            res = cloud.deploy_project_cloud(str(self.project_path), environment="production")
            self.assertTrue(res["ok"])
            self.assertEqual(len(res["stages"]), 3)
            stage_names = [s["name"] for s in res["stages"]]
            self.assertEqual(stage_names, ["prepare", "build", "release"])
            for s in res["stages"]:
                self.assertEqual(s["status"], "completed")
            self.assertEqual(res["url"], "https://my-app.laravel.cloud")

            # Verify saved last_deployment in .cloud/config.json
            cfg_file = self.project_path / ".cloud" / "config.json"
            self.assertTrue(cfg_file.is_file())
            data = json.loads(cfg_file.read_text(encoding="utf-8"))
            self.assertIn("last_deployment", data)
            self.assertEqual(data["last_deployment"]["status"], "completed")

    def test_cmd_cloud_cli_status(self):
        with patch("ui.agent_cli.resolve_site", return_value={"name": "my-cloud-app", "path": str(self.project_path)}):
            with patch("ui.laravel_cloud.find_cloud_cli", return_value=None):
                code = cmd_cloud(["status"], {"json": True})
                self.assertEqual(code, 0)

    def test_cmd_cloud_cli_deploy(self):
        with patch("ui.agent_cli.resolve_site", return_value={"name": "my-cloud-app", "path": str(self.project_path)}):
            # agent_cli imports the module as `laravel_cloud` (ui/ is on sys.path), a separate copy.
            with patch("laravel_cloud.find_cloud_cli", return_value=self.fake_cli()):
                code = cmd_cloud(["deploy"], {"json": True, "env": "staging"})
                self.assertEqual(code, 0)
            with patch("laravel_cloud.find_cloud_cli", return_value=None):
                self.assertEqual(cmd_cloud(["deploy"], {"json": True}), 1)

    def test_cmd_cloud_cli_link(self):
        with patch("ui.agent_cli.resolve_site", return_value={"name": "my-cloud-app", "path": str(self.project_path)}):
            code = cmd_cloud(["link", "custom-app"], {"json": True})
            self.assertEqual(code, 0)
            st = cloud.get_project_cloud_status(str(self.project_path))
            self.assertEqual(st["app_name"], "custom-app")

    def test_link_project_cloud_uses_cli_when_present(self):
        mock_proc = MagicMock(returncode=0, stdout="Linked https://real-app.laravel.cloud\n", stderr="")
        with patch("ui.laravel_cloud.find_cloud_cli", return_value="/usr/local/bin/cloud"):
            with patch("ui.laravel_cloud.subprocess.run", return_value=mock_proc) as run_mock:
                res = cloud.link_project_cloud(str(self.project_path), "real-app", "staging")
        self.assertTrue(res["ok"])
        self.assertTrue(res["cli_linked"])
        self.assertEqual(res["url"], "https://real-app.laravel.cloud")
        run_mock.assert_called_once()
        self.assertEqual(run_mock.call_args.args[0], ["/usr/local/bin/cloud", "link", "real-app", "--no-interaction"])

    def test_link_project_cloud_reports_cli_failure(self):
        mock_proc = MagicMock(returncode=1, stdout="", stderr="Authentication required")
        with patch("ui.laravel_cloud.find_cloud_cli", return_value="/usr/local/bin/cloud"):
            with patch("ui.laravel_cloud.subprocess.run", return_value=mock_proc):
                res = cloud.link_project_cloud(str(self.project_path), "fail-app")
        self.assertFalse(res["ok"])
        self.assertIn("Authentication required", res["error"])
        self.assertFalse((self.project_path / ".cloud" / "config.json").exists())


if __name__ == "__main__":
    unittest.main()

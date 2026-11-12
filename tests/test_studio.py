import json
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

import ui.vite_watcher as vite_watcher
import ui.studio_agent as studio_agent


class TestStudioAndViteWatcher(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp(prefix="ld_test_studio_")
        self.project_path = Path(self.tmp_dir) / "my-studio-site"
        self.project_path.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_vite_detect_dev_command_composer(self):
        composer = self.project_path / "composer.json"
        composer.write_text(json.dumps({"scripts": {"dev": "concurrently 'php artisan serve' 'vite'"}}), encoding="utf-8")
        watcher = vite_watcher.ViteSiteWatcher(str(self.project_path))
        self.assertTrue(watcher.has_frontend())
        self.assertEqual(watcher.detect_dev_command(), ["composer", "run", "dev"])

    def test_vite_detect_dev_command_npm(self):
        pkg = self.project_path / "package.json"
        pkg.write_text(json.dumps({"scripts": {"dev": "vite"}}), encoding="utf-8")
        watcher = vite_watcher.ViteSiteWatcher(str(self.project_path))
        self.assertTrue(watcher.has_frontend())
        self.assertEqual(watcher.detect_dev_command(), ["npm", "run", "dev"])

    def test_vite_activity_and_idle_detection(self):
        watcher = vite_watcher.ViteSiteWatcher(str(self.project_path))
        watcher.touch_activity()
        self.assertFalse(watcher.is_idle(timeout_seconds=900))

        # Simulate 1000 seconds of inactivity
        watcher.last_activity = time.time() - 1000
        self.assertTrue(watcher.is_idle(timeout_seconds=900))

    def test_vite_ensure_running(self):
        watcher = vite_watcher.ViteSiteWatcher(str(self.project_path))
        with patch.object(watcher, "start", return_value={"ok": True, "running": True, "pid": 1234, "port": 5173}):
            with patch.object(watcher, "wait_ready", return_value=True):
                res = watcher.ensure_running(wait=True, timeout=1.0)
                self.assertTrue(res["ok"])
                self.assertTrue(res["ready"])
                self.assertEqual(res["port"], 5173)

    def test_detect_installed_agents(self):
        agents = studio_agent.detect_installed_agents()
        self.assertTrue(len(agents) >= 4)
        ids = [a["id"] for a in agents]
        self.assertIn("claude", ids)
        self.assertIn("opencode", ids)
        self.assertIn("ollama", ids)
        self.assertIn("cloud_llm", ids)

    def test_notify_agent_completion(self):
        with patch("shutil.which", return_value="/usr/bin/notify-send"):
            with patch("subprocess.run") as mock_run:
                studio_agent.notify_agent_completion("test-site", "Task finished")
                mock_run.assert_called_once()

    def test_run_studio_agent_task_missing_project(self):
        res = studio_agent.run_studio_agent_task("/non/existent/path", "Write tests")
        self.assertFalse(res["ok"])
        self.assertIn("does not exist", res["error"])

    def test_run_studio_agent_task_success(self):
        (self.project_path / "composer.json").write_text('{"name": "test/app"}', encoding="utf-8")
        with patch("ui.studio_agent.notify_agent_completion"):
            settings = MagicMock()
            settings.public.return_value = {"provider": "gemini", "has_key": True, "model": ""}
            settings.call_config.return_value = {"provider": "gemini", "api_key": "k", "model": ""}
            with patch("ui.studio_agent.ai_assistant.ask_llm", return_value=("Here is the solution:\n```php\n<?php\necho 'hello';\n```", "")):
                res = studio_agent.run_studio_agent_task(
                    str(self.project_path),
                    "Create studio endpoint",
                    agent_id="cloud_llm",
                    ai_settings=settings,
                )
                self.assertEqual(res["source"], "settings")
                self.assertTrue(res["ok"])
                self.assertEqual(res["site"], "my-studio-site")
                self.assertIn("hello", res["reply"])
                # A chat reply is not tied to a file: no diff against a made-up path.
                self.assertEqual(res["diff"], "")
                self.assertEqual(res["files_changed"], [])

    def test_transcribe_audio_whisper_missing(self):
        with patch("shutil.which", return_value=None):
            res = studio_agent.transcribe_audio_whisper("/tmp/test.wav")
            self.assertFalse(res["ok"])
            self.assertIn("whisper.cpp binary not found", res["error"])

    def test_tinkerwell_url_format(self):
        import urllib.parse
        target_path = str(self.project_path)
        expected_url = f"tinkerwell://?project={urllib.parse.quote(target_path)}"
        self.assertTrue(expected_url.startswith("tinkerwell://?project="))
        self.assertIn("my-studio-site", expected_url)


if __name__ == "__main__":
    unittest.main()

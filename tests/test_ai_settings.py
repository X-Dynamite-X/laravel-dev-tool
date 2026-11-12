import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

UI_DIR = str(Path(__file__).resolve().parent.parent / "ui")
if UI_DIR not in sys.path:
    sys.path.insert(0, UI_DIR)  # vault.py imports its siblings (osutil) by bare name

from ui.ai_assistant import AISettings, ask_cloud_llm, propose_fix, revert_file_changes
from vault import VaultManager, HAS_CRYPTOGRAPHY


class TestAISettings(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_defaults_and_save_without_vault(self):
        s = AISettings(self.dir)
        self.assertEqual(s.public()["provider"], "ollama")
        self.assertFalse(s.public()["has_key"])

        pub = s.save("anthropic", model="", api_key="sk-test")
        self.assertTrue(pub["has_key"])
        self.assertEqual(pub["default_model"], "claude-sonnet-5-5")
        self.assertNotIn("api_key", pub)
        self.assertEqual(s.call_config()["api_key"], "sk-test")
        self.assertEqual(oct(os.stat(self.dir / "ai.json").st_mode & 0o777), "0o600")

        # None keeps the stored key, "" removes it
        s.save("anthropic", api_key=None)
        self.assertEqual(s.call_config()["api_key"], "sk-test")
        s.save("anthropic", api_key="")
        self.assertFalse(s.public()["has_key"])

    def test_rejects_bad_input(self):
        s = AISettings(self.dir)
        with self.assertRaises(ValueError):
            s.save("skynet")
        with self.assertRaises(ValueError):
            s.save("ollama", model="bad model; rm")
        with self.assertRaises(ValueError):
            s.save("ollama", ollama_url="file:///etc/passwd")

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, "python3-cryptography not installed")
    def test_key_is_encrypted_with_vault_and_survives_password_change(self):
        vault = VaultManager(self.dir)
        vault.set_master_key("first-pass")
        s = AISettings(self.dir, vault)
        s.save("openai", api_key="sk-secret")

        raw = json.loads((self.dir / "ai.json").read_text())
        self.assertTrue(raw["api_key"].startswith("enc:"))
        self.assertNotIn("sk-secret", (self.dir / "ai.json").read_text())
        self.assertTrue(s.public()["key_encrypted"])
        self.assertEqual(s.call_config()["api_key"], "sk-secret")

        vault.set_master_key("second-pass", old_password="first-pass", migrator=s.rekey)
        self.assertEqual(s.call_config()["api_key"], "sk-secret")

        vault.lock()
        with self.assertRaises(ValueError):
            s.call_config()

        vault.disable_vault("second-pass", migrator=s.rekey)
        raw = json.loads((self.dir / "ai.json").read_text())
        self.assertEqual(raw["api_key"], "sk-secret")


class TestAIErrors(unittest.TestCase):
    def test_missing_key_is_reported(self):
        reply, err = ask_cloud_llm("hi", "anthropic", "")
        self.assertIsNone(reply)
        self.assertIn("No API key", err)

    def test_propose_fix_surfaces_provider_error(self):
        d = tempfile.mkdtemp()
        try:
            res = propose_fix(d, "boom", ai_config={"provider": "ollama", "ollama_url": "http://127.0.0.1:9"})
            self.assertFalse(res["ai_connected"])
            self.assertTrue(res["ai_error"])
            self.assertIn("AI provider unavailable", res["explanation"])
        finally:
            shutil.rmtree(d, ignore_errors=True)

    def test_revert_outside_root_is_rejected(self):
        outside = tempfile.mkdtemp()
        project = tempfile.mkdtemp()
        try:
            f = Path(outside, "x.php")
            f.write_text("new")
            Path(outside, "x.php.ldbak").write_text("old")
            res = revert_file_changes(str(f), allowed_root=project)
            self.assertFalse(res["success"])
            self.assertEqual(f.read_text(), "new")
        finally:
            shutil.rmtree(outside, ignore_errors=True)
            shutil.rmtree(project, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()

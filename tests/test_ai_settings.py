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

from unittest import mock

from ui import ai_assistant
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
        self.assertTrue(raw["keys"]["openai"].startswith("enc:"))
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
        self.assertEqual(raw["keys"]["openai"], "sk-secret")


class TestProvidersAndModels(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        ai_assistant._MODELS_CACHE.clear()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_every_provider_keeps_its_own_key_and_model(self):
        s = AISettings(self.dir)
        s.save("anthropic", api_key="sk-ant-aaaaaaaaaaaa1111", model="claude-opus-5-5")
        s.save("openai", api_key="sk-proj-bbbbbbbbbb2222")
        pub = s.save("anthropic")  # switching back keeps both
        self.assertEqual(pub["provider"], "anthropic")
        self.assertEqual(pub["model"], "claude-opus-5-5")
        info = pub["provider_info"]
        self.assertTrue(info["anthropic"]["has_key"] and info["openai"]["has_key"])
        self.assertEqual(info["openai"]["key_hint"], "…2222")
        self.assertFalse(info["gemini"]["has_key"])
        self.assertEqual(s.call_config()["api_key"], "sk-ant-aaaaaaaaaaaa1111")
        self.assertEqual(s.call_config("openai")["api_key"], "sk-proj-bbbbbbbbbb2222")
        self.assertNotIn("sk-proj", json.dumps(pub))
        # Saving only the model keeps the key; "" model = the default
        s.save("openai", model="gpt-5")
        self.assertEqual(s.call_config("openai")["api_key"], "sk-proj-bbbbbbbbbb2222")
        self.assertEqual(s.save("openai", model="")["model"], "")
        with self.assertRaises(ValueError):
            s.save("openai", api_key="two words")

    def test_old_single_key_file_is_read_as_the_active_providers(self):
        (self.dir / "ai.json").write_text(json.dumps({"provider": "gemini", "model": "gemini-2.5-pro", "api_key": "AIzaOLD"}))
        s = AISettings(self.dir)
        pub = s.public()
        self.assertTrue(pub["has_key"])
        self.assertEqual(pub["model"], "gemini-2.5-pro")
        self.assertEqual(s.call_config()["api_key"], "AIzaOLD")
        s.save("openai")
        raw = json.loads((self.dir / "ai.json").read_text())
        self.assertNotIn("api_key", raw)
        self.assertEqual(raw["keys"], {"gemini": "AIzaOLD"})

    def test_custom_openai_compatible_server(self):
        s = AISettings(self.dir)
        self.assertFalse(s.save("custom")["ready"])
        with self.assertRaises(ValueError):
            s.save("custom", custom_url="ftp://x")
        pub = s.save("custom", custom_url="http://127.0.0.1:1234/v1/", model="qwen2.5-coder")
        self.assertTrue(pub["ready"])
        cfg = s.call_config()
        self.assertEqual(cfg["base_url"], "http://127.0.0.1:1234/v1")
        seen = {}

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return json.dumps({"choices": [{"message": {"content": "pong"}}]}).encode()

        def fake_open(req, timeout=0):
            seen["url"], seen["auth"] = req.full_url, req.get_header("Authorization")
            seen["body"] = json.loads(req.data)
            return Resp()

        with mock.patch("urllib.request.urlopen", fake_open):
            reply, err = ai_assistant.ask_llm("ping", cfg)
        self.assertEqual((reply, err), ("pong", ""))
        self.assertEqual(seen["url"], "http://127.0.0.1:1234/v1/chat/completions")
        self.assertIsNone(seen["auth"])  # no key: no Authorization header
        self.assertEqual(seen["body"]["model"], "qwen2.5-coder")

    def test_openrouter_uses_its_url(self):
        seen = {}

        def fake_open(req, timeout=0):
            seen["url"] = req.full_url
            raise OSError("offline")

        with mock.patch("urllib.request.urlopen", fake_open):
            _, err = ask_cloud_llm("hi", "openrouter", "sk-or-x", "openrouter/auto")
        self.assertEqual(seen["url"], "https://openrouter.ai/api/v1/chat/completions")
        self.assertIn("openrouter", err)

    def test_model_lists(self):
        calls = []

        def fake_get(url, headers, timeout=15):
            calls.append((url, headers))
            if "anthropic" in url:
                return {"data": [{"id": "claude-haiku-5-5", "display_name": "Claude Haiku 5.5"},
                                 {"id": "claude-opus-5-5", "display_name": "Claude Opus 5.5"}]}
            if "googleapis" in url:
                return {"models": [{"name": "models/gemini-2.5-pro", "displayName": "Gemini 2.5 Pro",
                                    "supportedGenerationMethods": ["generateContent"]},
                                   {"name": "models/text-embedding-004", "supportedGenerationMethods": ["embedContent"]}]}
            if "openai.com" in url:
                return {"data": [{"id": "gpt-5"}, {"id": "whisper-1"}, {"id": "text-embedding-3-small"}, {"id": "o4-mini"}]}
            if "openrouter" in url:
                return {"data": [{"id": "meta-llama/llama-3.3-70b:free", "name": "Llama 3.3 70B"}, {"id": "openai/gpt-5", "name": "GPT-5"}]}
            if "11434" in url:
                return {"models": [{"name": "qwen3:8b", "details": {"parameter_size": "8.2B"}}]}
            raise AssertionError(url)

        with mock.patch.object(ai_assistant, "_get_json", fake_get):
            res = ai_assistant.list_models({"provider": "anthropic", "api_key": "sk-ant-k"})
            self.assertTrue(res["live"])
            self.assertEqual([m["id"] for m in res["models"]], ["claude-opus-5-5", "claude-haiku-5-5"])
            self.assertEqual(calls[-1][1]["x-api-key"], "sk-ant-k")
            res = ai_assistant.list_models({"provider": "gemini", "api_key": "AIza"})
            self.assertEqual([m["id"] for m in res["models"]], ["gemini-2.5-pro"])
            res = ai_assistant.list_models({"provider": "openai", "api_key": "sk-x"})
            self.assertEqual([m["id"] for m in res["models"]], ["o4-mini", "gpt-5"])
            res = ai_assistant.list_models({"provider": "openrouter", "api_key": "sk-or-x"})
            self.assertEqual({m["group"] for m in res["models"]}, {"meta-llama", "openai"})
            self.assertIn("free", res["models"][0]["label"])
            res = ai_assistant.list_models({"provider": "ollama", "ollama_url": "http://127.0.0.1:11434"})
            self.assertEqual(res["models"][0]["label"], "qwen3:8b · 8.2B")
            n = len(calls)
            ai_assistant.list_models({"provider": "anthropic", "api_key": "sk-ant-k"})
            self.assertEqual(len(calls), n)  # cached
        # No key: only the default, nothing fetched
        res = ai_assistant.list_models({"provider": "groq", "api_key": ""})
        self.assertEqual((res["live"], [m["id"] for m in res["models"]]), (False, ["llama-3.3-70b-versatile"]))

    def test_model_list_error_is_readable(self):
        import urllib.error

        def fail(url, headers, timeout=15):
            raise urllib.error.HTTPError(url, 401, "Unauthorized", {}, None)

        with mock.patch.object(ai_assistant, "_get_json", fail):
            res = ai_assistant.list_models({"provider": "openai", "api_key": "sk-bad"})
        self.assertIn("invalid API key", res["error"])
        self.assertFalse(res["live"])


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

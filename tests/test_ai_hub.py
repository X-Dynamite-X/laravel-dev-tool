"""Unit tests for ui/ai_hub.py and ui/ai_assistant.py tool-calling + Cloudflare AI."""
import http.server
import json
import os
import shutil
import socketserver
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from ui import ai_assistant, ai_hub


class _MockSSEHandler(http.server.BaseHTTPRequestHandler):
    responses = []
    requests_seen = []

    def log_message(self, _fmt, *_args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        body = json.loads(raw) if raw else {}
        self.__class__.requests_seen.append({"path": self.path, "headers": dict(self.headers), "body": body})
        resp = self.__class__.responses.pop(0)
        status = resp.get("status", 200)
        payload = resp["sse"].encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class TestAiHubAndToolCalling(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ld_test_aihub_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_extract_log_errors_strips_ansi_and_finds_failures(self):
        raw = (
            "2026-11-26T10:00:00Z \x1b[32mRunning composer install\x1b[0m\n"
            "2026-11-26T10:00:05Z \x1b[31m##[error]PHP Fatal error: Call to undefined method App\\User::foo()\x1b[0m\n"
            "2026-11-26T10:00:06Z Process completed with exit code 1.\n"
        )
        extracted = ai_hub.extract_log_errors(raw)
        joined = "\n".join(extracted["highlights"])
        self.assertNotIn("\x1b[", joined)
        self.assertNotIn("\x1b[", extracted["tail"])
        self.assertIn("PHP Fatal error", joined)
        self.assertIn("exit code 1", joined)
        self.assertEqual(extracted["total_lines"], 3)

    def test_build_gh_run_failure_report_never_exposes_secret_values(self):
        gh = MagicMock()
        gh.list_workflow_jobs.return_value = {
            "ok": True,
            "jobs": [
                {
                    "id": 991,
                    "name": "laravel-tests",
                    "conclusion": "failure",
                    "steps": [
                        {"number": 1, "name": "Checkout", "conclusion": "success"},
                        {"number": 2, "name": "Run Pest", "conclusion": "failure"},
                    ],
                }
            ],
        }
        gh.get_job_logs.return_value = {
            "ok": True,
            "text": "PASS Tests\\Unit\\ExampleTest\n##[error]FAIL Tests\\Feature\\CheckoutTest\nAssertionError: expected 200 got 500\n",
        }
        gh.inspect_repo_cicd.return_value = {"ok": True, "workflows": []}
        gh.list_repo_secrets.return_value = {
            "ok": True,
            "secrets": [{"name": "VPS_SSH_KEY", "updated_at": "2026-11-01"}],
        }
        gh.list_repo_variables.return_value = {
            "ok": True,
            "variables": [{"name": "DEPLOY_PATH", "value": "/var/www/app"}],
        }

        report = ai_hub.build_gh_run_failure_report(gh, "acme", "shop", 12345)
        self.assertTrue(report["ok"])
        self.assertEqual(report["configured_secret_names"], ["VPS_SSH_KEY"])
        self.assertEqual(report["configured_variable_names"], ["DEPLOY_PATH"])
        self.assertEqual(len(report["jobs"]), 1)
        self.assertEqual(report["jobs"][0]["failed_steps"][0]["name"], "Run Pest")
        self.assertIn("AssertionError", "\n".join(report["jobs"][0]["error_excerpts"]))

    def test_conversation_crud_and_atomic_storage(self):
        with patch.dict(os.environ, {"LARAVEL_DEV_AI_HUB_DIR": str(self.tmp / "ai_hub")}):
            conv = ai_hub.create_conversation("github", "acme/shop", engine="copilot_acp")
            self.assertTrue(conv["id"])
            saved = ai_hub.append_conversation(
                "github", "acme/shop", conv["id"],
                [{"role": "user", "text": "Why did CI fail?"}, {"role": "agent", "text": "Missing PHP extension."}],
                engine="copilot_acp", session_id="ses_123",
            )
            self.assertEqual(saved["title"], "Why did CI fail?")
            self.assertEqual(saved["session_id"], "ses_123")

            listed = ai_hub.list_conversations("github", "acme/shop")
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["messages"], 2)

            self.assertTrue(ai_hub.delete_conversation("github", "acme/shop", conv["id"]))
            self.assertEqual(ai_hub.list_conversations("github", "acme/shop"), [])

    def test_available_engines_detects_cf_and_copilot(self):
        cf = MagicMock()
        cf.workers_ai_config.return_value = {
            "ok": True, "account_id": "acc123", "token": "tok",
            "base_url": "https://api.cloudflare.com/client/v4/accounts/acc123/ai/v1",
        }
        gh = MagicMock()
        gh.load_credentials.return_value = {"token": "ghp_test123", "username": "dev"}
        ai_settings = ai_assistant.AISettings(self.tmp, cloudflare_client=cf)
        with patch("shutil.which", side_effect=lambda b: "/usr/bin/copilot" if b == "copilot" else None):
            eng = ai_hub.available_engines(ai_settings, cf_client=cf, gh_client=gh)
        self.assertTrue(eng["copilot_acp"]["installed"])
        self.assertTrue(eng["copilot_acp"]["gh_connected"])
        self.assertTrue(eng["cloudflare_ai"]["ready"])
        self.assertEqual(eng["cloudflare_ai"]["account_id"], "acc123")

    def test_chat_with_tools_cloudflare_ai_and_ai_hub_tool_loop(self):
        turn1_sse = (
            'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"call_1","type":"function","function":{"name":"cf_list_zones","arguments":"{}"}}]}}]}\n\n'
            'data: [DONE]\n\n'
        )
        turn2_sse = (
            'data: {"choices":[{"delta":{"content":"You have 1 active zone: "}}]}\n\n'
            'data: {"choices":[{"delta":{"content":"example.com."}}]}\n\n'
            'data: [DONE]\n\n'
        )
        _MockSSEHandler.responses = [{"sse": turn1_sse}, {"sse": turn2_sse}]
        _MockSSEHandler.requests_seen = []

        with socketserver.TCPServer(("127.0.0.1", 0), _MockSSEHandler) as httpd:
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            try:
                cf = MagicMock()
                cf.workers_ai_config.return_value = {
                    "ok": True,
                    "provider": "cloudflare_ai",
                    "account_id": "acc123",
                    "api_key": "cf-secret-token",
                    "model": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
                    "base_url": f"http://127.0.0.1:{port}",
                }
                cf.list_zones.return_value = {"ok": True, "zones": [{"id": "z1", "name": "example.com", "status": "active"}]}
                deltas = []
                res = ai_hub.run_ai_hub_turn(
                    scope="cloudflare",
                    context_key="z1",
                    prompt="List my Cloudflare zones",
                    context={"zone_name": "example.com"},
                    engine="cloudflare_ai",
                    cf_client=cf,
                    on_delta=deltas.append,
                )
            finally:
                httpd.shutdown()

        self.assertTrue(res["ok"], res)
        self.assertIn("example.com", res["reply"])
        self.assertEqual("".join(deltas), "You have 1 active zone: example.com.")
        self.assertEqual(len(_MockSSEHandler.requests_seen), 2)
        self.assertEqual(_MockSSEHandler.requests_seen[0]["headers"].get("Authorization"), "Bearer cf-secret-token")
        cf.list_zones.assert_called_once()

    def test_chat_with_tools_anthropic_sse_tool_use(self):
        ant_sse = (
            'event: content_block_start\n'
            'data: {"type":"content_block_start","index":0,"content_block":{"type":"tool_use","id":"tu_1","name":"gh_list_repos","input":{}}}\n\n'
            'event: content_block_delta\n'
            'data: {"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":"{\\"per_page\\":5}"}}\n\n'
            'event: content_block_stop\n'
            'data: {"type":"content_block_stop","index":0}\n\n'
            'event: message_stop\n'
            'data: {"type":"message_stop"}\n\n'
        )
        _MockSSEHandler.responses = [{"sse": ant_sse}]
        _MockSSEHandler.requests_seen = []

        with socketserver.TCPServer(("127.0.0.1", 0), _MockSSEHandler) as httpd:
            port = httpd.server_address[1]
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            orig_req = ai_assistant.urllib.request.Request

            def _redirect_req(url, *args, **kwargs):
                if "api.anthropic.com" in url:
                    url = f"http://127.0.0.1:{port}/v1/messages"
                return orig_req(url, *args, **kwargs)

            try:
                with patch.object(ai_assistant.urllib.request, "Request", side_effect=_redirect_req):
                    res = ai_assistant.chat_with_tools(
                        [{"role": "system", "content": "GitHub helper"}, {"role": "user", "content": "Show repos"}],
                        tools=[{"name": "gh_list_repos", "description": "List repos", "inputSchema": {"type": "object", "properties": {}}}],
                        ai_config={"provider": "anthropic", "api_key": "sk-ant-test", "model": "claude-sonnet-4-5"},
                    )
            finally:
                httpd.shutdown()

        self.assertTrue(res["ok"], res)
        self.assertEqual(len(res["tool_calls"]), 1)
        self.assertEqual(res["tool_calls"][0]["name"], "gh_list_repos")
        self.assertEqual(res["tool_calls"][0]["arguments"], {"per_page": 5})


if __name__ == "__main__":
    unittest.main()

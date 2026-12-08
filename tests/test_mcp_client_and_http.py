"""Unit tests for ui/mcp_client.py, ui/mcp_http.py, ui/mcp_server.py expansions, and Studio MCP wiring."""
import json
import shutil
import socket
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock, patch

UI_DIR = str(Path(__file__).resolve().parent.parent / "ui")
if UI_DIR not in sys.path:
    sys.path.insert(0, UI_DIR)

from ui import mcp_client, mcp_http, mcp_server, studio_agent
from vault import HAS_CRYPTOGRAPHY, VaultManager


FAKE_STDIO_MCP = """\
import json, sys
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    msg = json.loads(line)
    mid = msg.get("id")
    method = msg.get("method")
    if method == "initialize":
        resp = {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "fake-ext-mcp", "version": "1.0"}}}
    elif method == "tools/list":
        resp = {"jsonrpc": "2.0", "id": mid, "result": {"tools": [{"name": "ping_ext", "description": "Echo input", "inputSchema": {"type": "object", "properties": {"msg": {"type": "string"}}}}]}}
    elif method == "tools/call":
        args = (msg.get("params") or {}).get("arguments") or {}
        resp = {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": "pong:" + str(args.get("msg", ""))}]}}
    elif mid is not None:
        resp = {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "unknown"}}
    else:
        continue
    sys.stdout.write(json.dumps(resp) + "\\n")
    sys.stdout.flush()
"""


class TestMcpClientAndHttp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ld_test_mcp_"))
        self.fake_script = self.tmp / "fake_mcp.py"
        self.fake_script.write_text(FAKE_STDIO_MCP, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_mcp_client_crud_import_and_live_stdio_handshake(self):
        mgr = mcp_client.McpClientManager(self.tmp)
        saved = mgr.save_server({
            "name": "Fake External App",
            "transport": "stdio",
            "command": sys.executable,
            "args": [str(self.fake_script)],
            "scopes": ["studio", "github"],
            "env": {"API_SECRET": "top-secret-123"},
        })
        sid = saved["id"]
        self.assertEqual(saved["scopes"], ["studio", "github"])
        # Secrets must be masked in public listing (never full plaintext)
        self.assertNotIn("top-secret-123", json.dumps(saved))
        self.assertIn("…", saved["env"]["API_SECRET"])

        # Live stdio verify handshake
        res = mgr.test_server(sid)
        self.assertTrue(res["ok"], res)
        self.assertEqual(len(res["tools"]), 1)
        self.assertEqual(res["tools"][0]["name"], "ping_ext")

        # Live tool call
        call = mgr.call_tool(sid, "ping_ext", {"msg": "hello"}, scope="studio")
        self.assertTrue(call["ok"], call)
        self.assertEqual(call["text"], "pong:hello")

        # Activity recorded
        act = mgr.get_activity(10)
        self.assertTrue(any(a["tool"] == "ping_ext" and a["ok"] for a in act))

        # Standard mcpServers JSON import
        imp = mgr.import_mcp_json(json.dumps({
            "mcpServers": {
                "my-http-app": {"url": "https://example.com/mcp", "headers": {"Authorization": "Bearer abc"}}
            }
        }), scopes=["cloudflare"])
        self.assertTrue(imp["ok"])
        self.assertEqual(imp["count"], 1)

        # ACP payload includes built-in + external stdio server for studio scope
        acp = mgr.acp_mcp_servers("studio", builtin_argv=["laravel-dev", "mcp"])
        names = [s["name"] for s in acp]
        self.assertIn("laravel-dev", names)
        self.assertTrue(any(s["command"] == sys.executable for s in acp))

        # Toggle & delete
        toggled = mgr.toggle_server(sid, False)
        self.assertFalse(toggled["enabled"])
        self.assertTrue(mgr.delete_server(sid)["ok"])

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, "python3-cryptography not installed")
    def test_mcp_client_vault_encryption_and_rekey(self):
        vault = VaultManager(self.tmp)
        vault.set_master_key("master-pass-123")
        mgr = mcp_client.McpClientManager(self.tmp, vault=vault)
        saved = mgr.save_server({
            "name": "Secure App",
            "transport": "http",
            "url": "https://example.com/mcp",
            "headers": {"Authorization": "Bearer super-secret-xyz"},
        })
        store_file = mgr.config_file
        raw_text = store_file.read_text(encoding="utf-8")
        self.assertNotIn("super-secret-xyz", raw_text)
        self.assertIn("enc:", raw_text)

        # Rekey when password changes and when vault is disabled
        vault.set_master_key("second-pass-456", old_password="master-pass-123", migrator=mgr.rekey_secrets)
        self.assertNotIn("super-secret-xyz", store_file.read_text(encoding="utf-8"))

        vault.disable_vault("second-pass-456", migrator=mgr.rekey_secrets)
        raw_after = store_file.read_text(encoding="utf-8")
        self.assertIn("super-secret-xyz", raw_after)
        self.assertEqual(mgr.list_servers()[0]["id"], saved["id"])

    def test_mcp_http_server_auth_and_jsonrpc(self):
        srv = mcp_http.McpHttpServer(self.tmp)
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", 0))
                free_port = s.getsockname()[1]

            st = srv.start(port=free_port)
            self.assertTrue(st["ok"], st)
            token = st["token"]
            url = st["url"]

            # 1. Health check works without auth
            with urllib.request.urlopen(f"http://127.0.0.1:{free_port}/health", timeout=5) as r:
                health = json.loads(r.read().decode("utf-8"))
            self.assertTrue(health["ok"])

            # 2. Unauthorized request gets 401
            req_noauth = urllib.request.Request(url, data=b'{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}',
                                                headers={"Content-Type": "application/json"}, method="POST")
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req_noauth, timeout=5)
            self.assertEqual(ctx.exception.code, 401)

            # 3. Authorized initialize + tools/list
            def rpc(tok, payload):
                req = urllib.request.Request(
                    url,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {tok}"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    return json.loads(resp.read().decode("utf-8"))

            init_r = rpc(token, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
            self.assertIn("serverInfo", init_r["result"])

            list_r = rpc(token, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
            tool_names = [t["name"] for t in list_r["result"]["tools"]]
            self.assertIn("list_projects", tool_names)
            self.assertIn("gh_list_repos", tool_names)
            self.assertIn("cf_list_zones", tool_names)
            self.assertIn("docker_list_containers", tool_names)
            self.assertIn("k8s_list_pods", tool_names)

            # 4. Token rotation immediately invalidates old token and activates new token
            rot = srv.rotate_token()
            new_token = rot["token"]
            self.assertNotEqual(token, new_token)
            with self.assertRaises(urllib.error.HTTPError) as ctx2:
                rpc(token, {"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": {}})
            self.assertEqual(ctx2.exception.code, 401)
            ok_after = rpc(new_token, {"jsonrpc": "2.0", "id": 4, "method": "tools/list", "params": {}})
            self.assertIn("tools", ok_after["result"])
        finally:
            srv.stop(persist=False)

    def test_mcp_server_install_client_config_creates_backup(self):
        fake_home = self.tmp / "home"
        cursor_dir = fake_home / ".cursor"
        cursor_dir.mkdir(parents=True)
        cfg_file = cursor_dir / "mcp.json"
        cfg_file.write_text(json.dumps({"mcpServers": {"other": {"command": "echo"}}}), encoding="utf-8")

        res = mcp_server.install_client_config("Cursor", "/usr/local/bin/laravel-dev", home=str(fake_home))
        self.assertTrue(res["ok"], res)
        self.assertTrue((cursor_dir / "mcp.json.bak").is_file())
        updated = json.loads(cfg_file.read_text(encoding="utf-8"))
        self.assertIn("other", updated["mcpServers"])
        self.assertIn("laravel-dev", updated["mcpServers"])

        # Client configs list includes new clients
        clients = [c["client"] for c in mcp_server.client_configs(str(fake_home))]
        self.assertIn("Claude Code", clients)
        self.assertIn("Cursor", clients)
        self.assertIn("OpenCode", clients)
        self.assertIn("GitHub Copilot CLI", clients)
        self.assertIn("Hermes Agent", clients)

    def test_studio_agent_runs_cloud_llm_with_mcp_tools(self):
        proj = self.tmp / "site"
        proj.mkdir()
        (proj / "composer.json").write_text('{"name":"demo/app"}', encoding="utf-8")
        mgr = mcp_client.McpClientManager(self.tmp)
        saved = mgr.save_server({
            "name": "Fake External",
            "transport": "stdio",
            "command": sys.executable,
            "args": [str(self.fake_script)],
            "scopes": ["studio"],
        })
        mgr.test_server(saved["id"])

        settings = MagicMock()
        settings.public.return_value = {"provider": "openai", "has_key": True, "model": "gpt-4o-mini"}
        settings.call_config.return_value = {"provider": "openai", "api_key": "k", "model": "gpt-4o-mini"}

        turns = [0]
        seen_tool_msgs = []

        def fake_chat_with_tools(messages, **kwargs):
            turns[0] += 1
            if turns[0] == 1:
                tool_names = [t["name"] for t in (kwargs.get("tools") or [])]
                ext_tool = next(n for n in tool_names if n.endswith("__ping_ext"))
                return {
                    "ok": True,
                    "text": "",
                    "tool_calls": [{"id": "c1", "name": ext_tool, "arguments": {"msg": "studio-ok"}}],
                    "error": "",
                }
            for m in messages:
                if m.get("role") == "tool":
                    seen_tool_msgs.append(m.get("content", ""))
            return {"ok": True, "text": "Verified MCP tool returned pong:studio-ok", "tool_calls": [], "error": ""}

        with patch("ui.studio_agent.ai_assistant.chat_with_tools", side_effect=fake_chat_with_tools), \
             patch("ui.studio_agent.notify_agent_completion"):
            res = studio_agent.run_studio_agent_task(
                str(proj),
                "Test external MCP tool",
                agent_id="cloud_llm",
                ai_settings=settings,
                mcp_client=mgr,
                ask_permission=lambda _req: {"decision": "allow"},
            )
        self.assertTrue(res["ok"], res)
        self.assertTrue(res["via_mcp"])
        self.assertIn("pong:studio-ok", res["reply"])
        self.assertTrue(any("pong:studio-ok" in c for c in seen_tool_msgs), seen_tool_msgs)


if __name__ == "__main__":
    unittest.main()

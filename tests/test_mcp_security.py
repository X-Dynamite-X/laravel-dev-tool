import base64
import re
import unittest
from pathlib import Path
from unittest import mock

from ui import mcp_server
from ui.mcp_server import process_message, validate_artisan_command, validate_readonly_sql


class TestReadonlySql(unittest.TestCase):
    def test_allows_reads(self):
        self.assertEqual(validate_readonly_sql("SELECT 1;"), "SELECT 1")
        self.assertEqual(validate_readonly_sql("  explain select * from users"), "explain select * from users")
        self.assertEqual(validate_readonly_sql("PRAGMA table_info(users)"), "PRAGMA table_info(users)")

    def test_rejects_writes_and_side_effects(self):
        for sql in [
            "DELETE FROM users",
            "SELECT 1; DROP TABLE users",
            "PRAGMA journal_mode=DELETE",
            "SELECT * FROM users INTO OUTFILE '/tmp/x'",
            "SELECT LOAD_FILE('/etc/passwd')",
            "SELECT * FROM users FOR UPDATE",
            "SELECT pg_sleep(30)",
            "SELECT SLEEP(10)",
        ]:
            with self.assertRaises(ValueError, msg=sql):
                validate_readonly_sql(sql)


class TestArtisanAllowlist(unittest.TestCase):
    def test_allows_inspection_commands(self):
        self.assertEqual(validate_artisan_command("route:list --json"), ["route:list", "--json"])
        self.assertEqual(validate_artisan_command("artisan about"), ["about"])
        self.assertEqual(validate_artisan_command('model:show "App\\Models\\User"'), ["model:show", "App\\Models\\User"])

    def test_rejects_destructive_commands(self):
        for cmd in ["migrate:fresh", "db:wipe", "tinker --execute=1", "down", "migrate", "help db:wipe", "", "route:list\nrm -rf /"]:
            with self.assertRaises(ValueError, msg=cmd):
                validate_artisan_command(cmd)


class TestPrivilegedTools(unittest.TestCase):
    def argv(self, name, **args):
        with mock.patch.object(mcp_server, "list_sites", return_value=[{"name": "shop"}]), \
             mock.patch("sites.php_versions", return_value=["8.4"]):
            return mcp_server.privileged_argv(name, args)[1:]

    def test_builds_fixed_commands(self):
        self.assertEqual(self.argv("service_control", service="nginx", action="restart"), ["service", "restart", "nginx"])
        self.assertEqual(self.argv("site_secure", project="shop"), ["secure", "shop"])
        self.assertEqual(self.argv("site_php_set", project="shop", version="8.4"), ["isolate", "shop", "8.4"])
        self.assertEqual(self.argv("xdebug_on_demand", version="8.4", action="enable"), ["php-debug-pool", "8.4", "enable"])

    def test_rejects_anything_else(self):
        for name, args in [
            ("service_control", {"service": "ssh", "action": "stop"}),
            ("service_control", {"service": "nginx; id", "action": "stop"}),
            ("service_control", {"service": "nginx", "action": "--help"}),
            ("site_secure", {"project": ""}),
            ("site_secure", {"project": "../etc"}),
            ("site_php_set", {"project": "shop", "version": "7.0"}),
            ("xdebug_on_demand", {"version": "8.4", "action": "rm"}),
        ]:
            with self.assertRaises(ValueError, msg=(name, args)):
                self.argv(name, **args)

    def test_runs_without_prompt_and_without_the_rpc_stdin(self):
        proc = mock.Mock(returncode=0, stdout="nginx: active", stderr="")
        with mock.patch.object(mcp_server.subprocess, "run", return_value=proc) as run:
            res = mcp_server.handle_tool_call("service_control", {"service": "nginx", "action": "restart"})
        self.assertEqual(res["output"], "nginx: active")
        self.assertEqual(run.call_args.kwargs["env"]["LARAVEL_DEV_NONINTERACTIVE"], "1")
        self.assertEqual(run.call_args.kwargs["stdin"], mcp_server.subprocess.DEVNULL)


class TestQueryDatabase(unittest.TestCase):
    def test_sql_is_passed_as_base64_and_rolled_back(self):
        captured = {}

        def fake_run(path, php_bin, script, timeout=15):
            captured["script"] = script
            return {"ok": True, "data": {"count": 0, "rows": []}}

        sql = "SELECT '{${system(\"id\")}}', '$HOME', 'مرحبا'"
        with mock.patch.object(mcp_server, "_find_project", return_value={"path": "/tmp/x", "php": "8.3"}), \
             mock.patch.object(mcp_server, "php_binary", return_value="php"), \
             mock.patch.object(mcp_server, "run_php_json", side_effect=fake_run):
            res = mcp_server.handle_tool_call("query_database", {"project": "x", "sql": sql})

        self.assertEqual(res, {"count": 0, "rows": []})
        script = captured["script"]
        # The raw SQL never appears in PHP source - only its base64 form
        self.assertNotIn("system", script)
        self.assertNotIn("$HOME", script)
        encoded = re.search(r"base64_decode\('([A-Za-z0-9+/=]+)'\)", script).group(1)
        self.assertEqual(base64.b64decode(encoded).decode("utf-8"), sql)
        self.assertIn("rollBack()", script)
        self.assertIn("return [", script)

    def test_query_errors_are_reported(self):
        with mock.patch.object(mcp_server, "_find_project", return_value={"path": "/tmp/x", "php": "8.3"}), \
             mock.patch.object(mcp_server, "php_binary", return_value="php"), \
             mock.patch.object(mcp_server, "run_php_json", return_value={"ok": False, "error": "no such table"}):
            resp = process_message({"jsonrpc": "2.0", "id": 9, "method": "tools/call",
                                    "params": {"name": "query_database", "arguments": {"project": "x", "sql": "SELECT * FROM nope"}}})
        self.assertTrue(resp["result"]["isError"])
        self.assertIn("no such table", resp["result"]["content"][0]["text"])


class TestJsonRpc(unittest.TestCase):
    def test_notifications_get_no_reply(self):
        self.assertIsNone(process_message({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertIsNone(process_message({"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {}}))

    def test_unknown_method_with_id_is_an_error(self):
        resp = process_message({"jsonrpc": "2.0", "id": 4, "method": "nope"})
        self.assertEqual(resp["error"]["code"], -32601)


class TestClientDiscovery(unittest.TestCase):
    def test_detects_scopes_and_broken_commands(self):
        import json as _json, shutil as _shutil, tempfile as _tempfile
        home = Path(_tempfile.mkdtemp())
        try:
            (home / ".claude.json").write_text(_json.dumps({
                "mcpServers": {"other": {"command": "npx", "args": ["x"]}},
                "projects": {"/work/shop": {"mcpServers": {"ld": {"command": "/nope/laravel-dev", "args": ["mcp"]}}}},
            }))
            (home / ".cursor").mkdir()
            (home / ".cursor" / "mcp.json").write_text(_json.dumps({"mcpServers": {"laravel-dev": {"command": "/bin/true-laravel-dev", "args": ["mcp"]}}}))
            res = {c["client"]: c for c in mcp_server.client_configs(str(home))}
            cc = res["Claude Code"]
            self.assertTrue(cc["configured"])
            self.assertEqual(cc["servers"][0]["scope"], "project:/work/shop")
            self.assertFalse(cc["servers"][0]["command_ok"])
            self.assertTrue(res["Cursor"]["configured"])
            self.assertFalse(res["Claude Desktop"]["exists"])
        finally:
            _shutil.rmtree(home, ignore_errors=True)

    def test_protocol_negotiation(self):
        init = lambda v: process_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": v}})["result"]["protocolVersion"]
        self.assertEqual(init("2024-11-05"), "2024-11-05")
        self.assertEqual(init("2025-06-18"), "2025-06-18")
        self.assertEqual(init("1999-01-01"), mcp_server.SUPPORTED_PROTOCOLS[-1])


if __name__ == "__main__":
    unittest.main()

import io
import os
import unittest
import json
from unittest.mock import patch, MagicMock
from ui.mcp_server import process_message, MCP_TOOLS, run_privileged_cli, run_stdio_server


class TestMcpServer(unittest.TestCase):
    def test_initialize(self):
        req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {}
        }
        resp = process_message(req)
        self.assertEqual(resp["id"], 1)
        self.assertIn("protocolVersion", resp["result"])
        self.assertEqual(resp["result"]["serverInfo"]["name"], "laravel-dev-mcp")

    def test_tools_list(self):
        req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {}
        }
        resp = process_message(req)
        self.assertEqual(resp["id"], 2)
        tools = resp["result"]["tools"]
        tool_names = [t["name"] for t in tools]
        self.assertIn("list_projects", tool_names)
        self.assertIn("get_routes", tool_names)
        self.assertIn("run_doctor", tool_names)

    def test_tool_call_list_projects(self):
        req = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "list_projects",
                "arguments": {}
            }
        }
        resp = process_message(req)
        self.assertEqual(resp["id"], 3)
        self.assertIn("content", resp["result"])
        data = json.loads(resp["result"]["content"][0]["text"])
        self.assertIsInstance(data, list)

    def test_run_privileged_cli_sets_noninteractive_and_raises_permission_error(self):
        proc = MagicMock(returncode=1, stdout="", stderr="Error: command requires elevated privileges (sudo password needed)")
        with patch("ui.mcp_server.subprocess.run", return_value=proc) as run_mock:
            with self.assertRaises(PermissionError):
                run_privileged_cli(["laravel-dev", "restart"])
        self.assertEqual(run_mock.call_args.kwargs["env"].get("LARAVEL_DEV_NONINTERACTIVE"), "1")

    def test_run_stdio_server_sets_noninteractive_env(self):
        fake_stdin = io.StringIO("")
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("LARAVEL_DEV_NONINTERACTIVE", None)
            with patch("sys.stdin", fake_stdin):
                run_stdio_server()
            self.assertEqual(os.environ.get("LARAVEL_DEV_NONINTERACTIVE"), "1")


if __name__ == "__main__":
    unittest.main()

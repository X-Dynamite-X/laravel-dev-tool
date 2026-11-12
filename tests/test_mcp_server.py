import unittest
import json
from ui.mcp_server import process_message, MCP_TOOLS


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


if __name__ == "__main__":
    unittest.main()

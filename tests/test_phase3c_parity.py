import base64
import configparser
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "ui") not in sys.path:
    sys.path.insert(0, str(REPO / "ui"))

import app as app_entry  # noqa: E402
from ui import team_config  # noqa: E402
from ui.agent_cli import cmd_init  # noqa: E402
from ui.tunnel_auth_proxy import make_handler  # noqa: E402


class TestTunnelAuthProxy(unittest.TestCase):
    def setUp(self):
        captured = {}
        self.captured = captured

        class UpstreamHandler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):  # noqa: A003
                return

            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                captured["method"] = "POST"
                captured["path"] = self.path
                captured["host"] = self.headers.get("Host")
                captured["auth"] = self.headers.get("Authorization")
                captured["body"] = self.rfile.read(length).decode("utf-8")
                payload = b'{"status":"proxied"}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_GET(self):
                captured["method"] = "GET"
                captured["path"] = self.path
                captured["host"] = self.headers.get("Host")
                captured["auth"] = self.headers.get("Authorization")
                payload = b"hello-site"
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

        self.upstream = ThreadingHTTPServer(("127.0.0.1", 0), UpstreamHandler)
        self.up_port = self.upstream.server_address[1]
        self.up_thread = threading.Thread(target=self.upstream.serve_forever, daemon=True)
        self.up_thread.start()

        handler_cls = make_handler("127.0.0.1", self.up_port, "devuser", "s3cr3t", "myapp.test")
        self.proxy = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
        self.proxy_port = self.proxy.server_address[1]
        self.proxy_thread = threading.Thread(target=self.proxy.serve_forever, daemon=True)
        self.proxy_thread.start()

    def tearDown(self):
        self.proxy.shutdown()
        self.proxy.server_close()
        self.upstream.shutdown()
        self.upstream.server_close()

    def test_rejects_missing_and_invalid_credentials(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.proxy_port, timeout=5)
        conn.request("GET", "/dashboard")
        resp = conn.getresponse()
        resp.read()
        self.assertEqual(resp.status, 401)
        self.assertIn('Basic realm="Laravel Dev Tunnel"', resp.getheader("WWW-Authenticate", ""))
        conn.close()

        bad_tok = base64.b64encode(b"devuser:wrong").decode("ascii")
        conn = http.client.HTTPConnection("127.0.0.1", self.proxy_port, timeout=5)
        conn.request("GET", "/dashboard", headers={"Authorization": f"Basic {bad_tok}"})
        resp = conn.getresponse()
        resp.read()
        self.assertEqual(resp.status, 401)
        conn.close()

    def test_forwards_valid_request_with_host_header_and_strips_auth(self):
        tok = base64.b64encode(b"devuser:s3cr3t").decode("ascii")
        conn = http.client.HTTPConnection("127.0.0.1", self.proxy_port, timeout=5)
        conn.request(
            "POST",
            "/api/ping?x=1",
            body="hello=world",
            headers={"Authorization": f"Basic {tok}", "Content-Type": "application/x-www-form-urlencoded"},
        )
        resp = conn.getresponse()
        body = resp.read().decode("utf-8")
        conn.close()

        self.assertEqual(resp.status, 200)
        self.assertEqual(body, '{"status":"proxied"}')
        self.assertEqual(self.captured["method"], "POST")
        self.assertEqual(self.captured["path"], "/api/ping?x=1")
        self.assertEqual(self.captured["host"], "myapp.test")
        self.assertEqual(self.captured["body"], "hello=world")
        self.assertIsNone(self.captured["auth"])


class TestPhase3CParity(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ld_p3c_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_bash_syntax_for_modified_managers_and_cli(self):
        for rel in ("bin/laravel-dev", "core/ServiceManager.sh", "core/TunnelManager.sh", "core/TeamManager.sh"):
            res = subprocess.run(["bash", "-n", str(REPO / rel)], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"{rel}: {res.stderr}")

    def test_tunnel_manager_auth_proxy_and_subdomain_validation(self):
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        fake_cf = bin_dir / "cloudflared"
        fake_cf.write_text(
            "#!/usr/bin/env bash\n"
            "echo '2026-01-01 https://mock-auth-demo.trycloudflare.com'\n"
            "sleep 15\n",
            encoding="utf-8",
        )
        fake_cf.chmod(0o755)

        env = dict(os.environ)
        env["HOME"] = str(self.tmp)
        env["XDG_CONFIG_HOME"] = str(self.tmp / "cfg")
        env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"

        bad_auth = subprocess.run(
            ["bash", "-c", f'source "{REPO}/core/TunnelManager.sh"; BASE_DIR="{REPO}"; start_tunnel myapp quick "" "invalid-no-colon"'],
            env=env, capture_output=True, text=True,
        )
        self.assertNotEqual(bad_auth.returncode, 0)
        self.assertIn("username:password", bad_auth.stderr)

        bad_sub = subprocess.run(
            ["bash", "-c", f'source "{REPO}/core/TunnelManager.sh"; BASE_DIR="{REPO}"; get_project_field() {{ echo ""; }}; start_tunnel myapp quick "" "" "app.example.com"'],
            env=env, capture_output=True, text=True,
        )
        self.assertNotEqual(bad_sub.returncode, 0)
        self.assertIn("--subdomain", bad_sub.stderr)

        ok_auth = subprocess.run(
            [
                "bash", "-c",
                f'source "{REPO}/core/TunnelManager.sh"; '
                f'BASE_DIR="{REPO}"; '
                'get_project_field() { [[ "$2" == "DOMAIN" ]] && echo "myapp.test" || echo "80"; }; '
                'start_tunnel myapp quick "" "alice:s3cr3t" && '
                'cat "$(tunnel_json_file myapp)" && '
                'test -f "$(tunnel_auth_pid_file myapp)" && '
                'stop_tunnel myapp && '
                'test ! -f "$(tunnel_auth_pid_file myapp)"',
            ],
            env=env, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(ok_auth.returncode, 0, ok_auth.stderr + ok_auth.stdout)
        self.assertIn('"auth": true', ok_auth.stdout)
        self.assertIn("https://mock-auth-demo.trycloudflare.com", ok_auth.stdout)

    def test_service_manager_rustfs_and_mongodb_definitions(self):
        content = (REPO / "core" / "ServiceManager.sh").read_text(encoding="utf-8")
        self.assertIn("--address 127.0.0.1:9878", content, "RustFS missing --address flag")
        self.assertIn("mongodb-org-8.0.list", content, "MongoDB APT repo missing")
        self.assertNotIn("ExecStart=$bin_dest --port 9878 --data-dir /var/lib/rustfs", content)
        self.assertIn("CREATE EXTENSION IF NOT EXISTS", content, "pg extension SQL missing")
        self.assertIn('version="${4:-}"', content, "multi-version instance parameter missing")

    def test_sanitize_env_example_and_cmd_init_existing_config(self):
        proj = self.tmp / "site"
        proj.mkdir()
        (proj / ".env").write_text(
            "APP_NAME=Demo\nAPP_KEY=base64:secretkey123\nDB_CONNECTION=pgsql\nDB_PASSWORD=supersecret\nSTRIPE_TOKEN=rk_live_999\n",
            encoding="utf-8",
        )
        ex = team_config.sanitize_env_example(proj)
        self.assertIsNotNone(ex)
        ex_text = ex.read_text(encoding="utf-8")
        self.assertIn("APP_NAME=Demo", ex_text)
        self.assertIn("DB_CONNECTION=pgsql", ex_text)
        self.assertIn("APP_KEY=\n", ex_text)
        self.assertIn("DB_PASSWORD=\n", ex_text)
        self.assertIn("STRIPE_TOKEN=\n", ex_text)
        self.assertNotIn("supersecret", ex_text)
        self.assertNotIn("rk_live_999", ex_text)

        clone_proj = self.tmp / "cloned"
        clone_proj.mkdir()
        (clone_proj / ".env.example").write_text("APP_NAME=Clone\nDB_CONNECTION=mysql\n", encoding="utf-8")
        (clone_proj / "laravel-dev.yml").write_text('version: 1\nphp: "8.4"\nnode: "22"\n', encoding="utf-8")
        with patch("ui.agent_cli.resolve_site", return_value={"name": "cloned", "path": str(clone_proj)}):
            code = cmd_init([], {"json": True})
        self.assertEqual(code, 0)
        self.assertTrue((clone_proj / ".env").is_file())
        self.assertIn("APP_NAME=Clone", (clone_proj / ".env").read_text(encoding="utf-8"))
        self.assertEqual((clone_proj / ".nvmrc").read_text(encoding="utf-8").strip(), "22")

        site = {"name": "cloned", "path": str(clone_proj), "php": "8.3"}
        for rc in (0, 1):
            with patch("ui.agent_cli.resolve_site", return_value=site), \
                 patch("ui.agent_cli.subprocess.run", return_value=type("P", (), {"returncode": rc})()) as run:
                self.assertEqual(cmd_init([], {"json": True}), 0)
                run.assert_not_called()  # never applies without being asked
                self.assertEqual(cmd_init([], {"json": True, "apply": True}), rc)
                self.assertEqual(run.call_args.args[0][1:], ["team", "apply", "cloned"])

    def test_app_launch_args_and_desktop_actions(self):
        hidden, route = app_entry.parse_launch_args(["--hidden", "--page=github"])
        self.assertTrue(hidden)
        self.assertEqual(route, "page=github")

        hidden2, route2 = app_entry.parse_launch_args(["--site", "shop", "--tab", "tinker"])
        self.assertFalse(hidden2)
        self.assertEqual(route2, "site=shop&tab=tinker")

        cp = configparser.ConfigParser(interpolation=None)
        cp.read(REPO / "assets" / "laravel-dev.desktop", encoding="utf-8")
        actions = [a for a in cp["Desktop Entry"]["Actions"].split(";") if a]
        self.assertIn("GitHub", actions)
        self.assertIn("Tinker", actions)
        self.assertIn("Dumps", actions)
        for act in actions:
            sec = f"Desktop Action {act}"
            self.assertIn(sec, cp)
            self.assertTrue(cp[sec]["Exec"].strip())


if __name__ == "__main__":
    unittest.main()

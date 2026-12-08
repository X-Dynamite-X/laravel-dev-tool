"""Debug session: php/debug_prepend.php decides per request whether to start Xdebug.

Runs PHP's built-in server with a stub xdebug_connect_to_client() (Xdebug itself is not
needed) and checks which hosts / flag files start a session.
"""
import json
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PHP = shutil.which("php")

STUB = """<?php
function xdebug_connect_to_client() { header('X-Stub-Connected: 1'); return true; }
function xdebug_is_debugger_active() { return false; }
require %r;
""" % str(REPO / "php" / "debug_prepend.php")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@unittest.skipUnless(PHP, "php not installed")
class TestDebugPrepend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.flags = cls.tmp / "flags"
        cls.flags.mkdir()
        docroot = cls.tmp / "public"
        docroot.mkdir()
        (docroot / "index.php").write_text("<?php echo 'ok';")
        (cls.tmp / "stub.php").write_text(STUB)
        cls.port = free_port()
        cls.proc = subprocess.Popen(
            [PHP, "-n", "-d", f"auto_prepend_file={cls.tmp / 'stub.php'}", "-S", f"127.0.0.1:{cls.port}", "-t", str(docroot)],
            env={"LARAVEL_DEV_DEBUG_DIR": str(cls.flags), "PATH": "/usr/bin:/bin"},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", cls.port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(timeout=5)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def request(self, host, ua="Mozilla/5.0"):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/index.php", headers={"Host": host, "User-Agent": ua})
        with opener.open(req, timeout=5) as resp:
            return resp.headers.get("X-Stub-Connected") == "1", resp.headers.get("X-Laravel-Dev-Debug"), resp.read()

    def arm(self, domain, seconds):
        (self.flags / f"{domain}.json").write_text(json.dumps({"expires_at": int(time.time()) + seconds}))

    def tearDown(self):
        for f in self.flags.glob("*.json"):
            f.unlink()

    def test_not_armed_does_nothing(self):
        connected, header, body = self.request("api.shopjo.test")
        self.assertFalse(connected)
        self.assertIsNone(header)
        self.assertEqual(body, b"ok")

    def test_armed_site_starts_session_for_any_request(self):
        self.arm("api.shopjo.test", 600)
        connected, header, body = self.request("api.shopjo.test")
        self.assertTrue(connected)
        self.assertEqual(header, "session")
        self.assertEqual(body, b"ok")
        # Host with port, as sent by a frontend calling the API on a custom port
        self.assertTrue(self.request("api.shopjo.test:8080")[0])

    def test_subdomains_follow_parent_site(self):
        self.arm("shop.test", 600)
        self.assertTrue(self.request("feature-auth.shop.test")[0])
        self.assertFalse(self.request("othershop.test")[0])

    def test_other_sites_unaffected(self):
        self.arm("api.shopjo.test", 600)
        self.assertFalse(self.request("front.shopjo.test")[0])

    def test_expired_session_is_ignored(self):
        self.arm("api.shopjo.test", -5)
        self.assertFalse(self.request("api.shopjo.test")[0])

    def test_uptime_pings_are_not_debugged(self):
        self.arm("api.shopjo.test", 600)
        self.assertFalse(self.request("api.shopjo.test", ua="LaravelDev-Uptime/1.0")[0])

    def test_hostile_host_header_is_ignored(self):
        self.arm("api.shopjo.test", 600)
        self.assertFalse(self.request("../../etc/passwd")[0])


class TestDebugSessionCli(unittest.TestCase):
    """debug_session_on/off/status with the sudo-only setup step stubbed out."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_bash(self, script):
        stubs = f"""
BASE_DIR={REPO}
get_project_domain() {{ echo "api.shopjo.test"; }}
get_project_php_version() {{ echo "8.4"; }}
get_project_field() {{ [[ "$2" == RUNTIME ]] && echo "${{RUNTIME_STUB:-php-fpm}}"; return 0; }}
get_nginx_config_path() {{ echo "{self.tmp}/vhost.conf"; }}
debug_session_setup() {{ :; }}
"""
        cmd = f"source {REPO}/core/DebugSessionManager.sh\nDEBUG_SESSION_DIR={self.tmp}\n{stubs}\n{script}"
        return subprocess.run(["bash", "-c", cmd], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def test_on_status_off(self):
        res = self.run_bash("debug_session_on back-end 15")
        self.assertEqual(res.returncode, 0, res.stdout)
        flag = json.loads((self.tmp / "api.shopjo.test.json").read_text())
        self.assertAlmostEqual(flag["expires_at"], time.time() + 900, delta=5)

        status = json.loads(self.run_bash("debug_session_status back-end").stdout)
        self.assertTrue(status["armed"])
        self.assertGreater(status["remaining_seconds"], 880)

        self.assertEqual(self.run_bash("debug_session_off back-end").returncode, 0)
        self.assertFalse((self.tmp / "api.shopjo.test.json").exists())
        status = json.loads(self.run_bash("debug_session_status back-end").stdout)
        self.assertFalse(status["armed"])

    def test_rejects_bad_minutes_and_octane(self):
        self.assertNotEqual(self.run_bash("debug_session_on back-end 0").returncode, 0)
        self.assertNotEqual(self.run_bash("debug_session_on back-end abc").returncode, 0)
        res = self.run_bash("RUNTIME_STUB=octane debug_session_on back-end 10")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Octane", res.stdout)


if __name__ == "__main__":
    unittest.main()

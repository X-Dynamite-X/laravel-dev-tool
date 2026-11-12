"""Regression tests for problems found while reviewing the Herd-parity work."""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "ui"))

PY = sys.executable


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@unittest.skipUnless(shutil.which("php"), "php is required")
class TestParkDispatcher(unittest.TestCase):
    """php/park_dispatcher.php behind PHP's built-in server (same code path as PHP-FPM)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        sites, other = cls.tmp / "Sites", cls.tmp / "Code"
        (sites / "wp" / "wp-admin").mkdir(parents=True)
        (sites / "wp" / "wp-config.php").write_text('<?php define("DB_PASSWORD", "s3cret"); echo "EXECUTED";')
        (sites / "wp" / "index.php").write_text('<?php echo "WP-INDEX";')
        (sites / "wp" / "wp-admin" / "index.php").write_text('<?php echo "ADMIN";')
        (sites / "shop" / "public").mkdir(parents=True)
        (sites / "shop" / "public" / "index.php").write_text('<?php echo "LARAVEL " . $_SERVER["REQUEST_URI"];')
        (sites / "shop" / "public" / "my file.css").write_text("body{}")
        (sites / "shop" / ".env").write_text("SECRET=1")
        (other / "blog" / "public").mkdir(parents=True)
        (other / "blog" / "public" / "index.php").write_text('<?php echo "BLOG";')
        cls.port = free_port()
        env = dict(os.environ, LARAVEL_DEV_PARKED_DIRS=f"{sites}:{other}")
        cls.server = subprocess.Popen(["php", "-S", f"127.0.0.1:{cls.port}", str(REPO / "php" / "park_dispatcher.php")],
                                      cwd=str(cls.tmp), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", cls.port), timeout=0.1).close()
                break
            except OSError:
                time.sleep(0.1)

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate()
        cls.server.wait()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def get(self, host, path):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", headers={"Host": host})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_php_files_are_executed_never_shown_as_source(self):
        status, body = self.get("wp.test", "/wp-config.php")
        self.assertEqual(status, 200)
        self.assertEqual(body, "EXECUTED")
        self.assertNotIn("s3cret", body)

    def test_directory_index(self):
        self.assertEqual(self.get("wp.test", "/wp-admin/")[1], "ADMIN")

    def test_front_controller_and_encoded_static_files(self):
        self.assertEqual(self.get("shop.test", "/users/5")[1], "LARAVEL /users/5")
        self.assertEqual(self.get("shop.test", "/my%20file.css")[1], "body{}")

    def test_traversal_and_dotfiles_blocked(self):
        for path in ("/%2e%2e/.env", "/.env", "/../.env"):
            status, body = self.get("shop.test", path)
            self.assertNotIn("SECRET", body, path)

    def test_second_parked_directory_and_404(self):
        self.assertEqual(self.get("blog.test", "/")[1], "BLOG")
        self.assertEqual(self.get("nope.test", "/")[0], 404)


class TestBashFixes(unittest.TestCase):
    def bash(self, script, env=None):
        full_env = dict(os.environ, **(env or {}))
        return subprocess.run(["bash", "-c", script], text=True, capture_output=True, env=full_env, cwd=str(REPO))

    def test_secured_text_output_with_certificates(self):
        if not shutil.which("openssl"):
            self.skipTest("openssl missing")
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(tmp / "a.test-key.pem"),
                        "-out", str(tmp / "a.test.pem"), "-days", "10", "-subj", "/CN=a.test"], capture_output=True, check=True)
        res = self.bash("source core/CertManager.sh; run_as_desktop_user(){ :; }; ssl_secured_list",
                        {"SSL_CERT_DIR": str(tmp), "PATH": f"{Path(PY).parent}:/usr/bin:/bin"})
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("a.test", res.stdout)
        self.assertIn("Expiring Soon", res.stdout)

    def test_init_is_not_fresh_by_default(self):
        bin_text = (REPO / "bin" / "laravel-dev").read_text()
        self.assertNotIn("${INIT_FRESH:+--fresh}", bin_text)

    def test_park_paths_are_validated(self):
        res = self.bash('source core/ParkManager.sh; for p in "/ok/Code" "/a:b" \'/a"b\'; do park_validate_path "$p" 2>/dev/null && echo "ok $p" || echo "bad $p"; done')
        self.assertEqual(res.stdout.split("\n")[:3], ["ok /ok/Code", "bad /a:b", 'bad /a"b'])

    def test_proxy_rejects_code_in_target_and_unknown_unproxy(self):
        stubs = ('require_system_access(){ :; }; sudo_cmd(){ echo "SUDO $*"; }; ensure_domain_ssl(){ :; }; '
                 'ensure_domain_mapping(){ :; }; create_nginx_proxy(){ echo "PROXY $*"; }; remove_nginx_site(){ echo "REMOVED $*"; }; '
                 'get_nginx_config_path(){ echo /nonexistent/$1; }; ')
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        env = {"XDG_CONFIG_HOME": tmp, "PATH": f"{Path(PY).parent}:/usr/bin:/bin"}
        bad = self.bash(stubs + "source core/ProxyManager.sh; proxy_add api \"http://x:80/'+__import__('os').system('id')+'\"", env)
        self.assertNotEqual(bad.returncode, 0)
        self.assertNotIn("uid=", bad.stdout)
        ok = self.bash(stubs + "source core/ProxyManager.sh; proxy_add api http://localhost:8080", env)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("proxy_pass http://localhost:8080;", ok.stdout)
        data = json.loads((Path(tmp) / "laravel-dev" / "proxies.json").read_text())
        self.assertEqual(data[0]["url"], "http://localhost:8080")
        # unproxy of a name that is not a proxy (e.g. a real project) must not remove anything
        res = self.bash(stubs + "source core/ProxyManager.sh; proxy_remove shop", env)
        self.assertNotEqual(res.returncode, 0)
        self.assertNotIn("REMOVED", res.stdout)


class TestWorkspaceFixes(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.parent, self.wt = self.tmp / "parent", self.tmp / "wt"
        self.parent.mkdir()
        self.wt.mkdir()
        (self.wt / "artisan").write_text("")
        (self.parent / ".env").write_text("APP_URL=http://shop.test\nSESSION_DOMAIN=shop.test\n"
                                          "SANCTUM_STATEFUL_DOMAINS=localhost,shop.test\nDB_CONNECTION=sqlite\n"
                                          "DB_DATABASE=database/database.sqlite\n")
        bindir = self.tmp / "bin"
        bindir.mkdir()
        self.log = self.tmp / "migrate.log"
        (bindir / "php").write_text(f"#!/bin/sh\necho migrate >> {self.log}\n")
        (bindir / "php").chmod(0o755)
        self.env = dict(os.environ, PATH=f"{bindir}:{os.environ['PATH']}")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def post_create(self, *extra):
        return subprocess.run([PY, str(REPO / "ui" / "workspaces.py"), "post-create", str(self.parent), str(self.wt),
                               "feature-x", "shop.test", "http", *extra], capture_output=True, text=True, env=self.env)

    def test_shared_database_is_never_migrated(self):
        res = self.post_create()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse(self.log.exists(), "the parent's database must not get this branch's migrations")
        self.post_create("--database=empty")
        self.assertTrue(self.log.exists())

    def test_env_domains_like_herd(self):
        self.post_create()
        env = (self.wt / ".env").read_text()
        self.assertIn("SESSION_DOMAIN=feature-x.shop.test", env)
        self.assertIn("SANCTUM_STATEFUL_DOMAINS=localhost,feature-x.shop.test", env)

    def test_hook_lists(self):
        (self.parent / "laravel-dev.yml").write_text(
            "workspaces:\n  hooks:\n    after_create:\n      - echo one > hook1\n      - echo two > hook2\n")
        res = self.post_create()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((self.wt / "hook1").is_file() and (self.wt / "hook2").is_file())
        import workspaces
        parsed = workspaces.parse_yaml_fallback((self.parent / "laravel-dev.yml").read_text())
        self.assertEqual(parsed["workspaces"]["hooks"]["after_create"], ["echo one > hook1", "echo two > hook2"])


class TestSiteServicesCredentials(unittest.TestCase):
    def test_switch_keeps_existing_credentials(self):
        import site_services
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / ".env").write_text("DB_CONNECTION=mysql\nDB_DATABASE=shop\nDB_USERNAME=me\nDB_PASSWORD=secret\n")
        site_services.set_site_service(str(tmp), "database", "mariadb")
        env = (tmp / ".env").read_text()
        self.assertIn("DB_USERNAME=me", env)
        self.assertIn("DB_PASSWORD=secret", env)
        with self.assertRaises(ValueError):
            site_services.set_site_service(str(tmp), "database", "mysql", database_name="x`; drop")


class TestCloudNeverFakesDeployments(unittest.TestCase):
    def test_no_cli_no_success(self):
        import laravel_cloud
        from unittest import mock
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "composer.json").write_text("{}")
        with mock.patch.object(laravel_cloud, "find_cloud_cli", return_value=None):
            res = laravel_cloud.deploy_project_cloud(str(tmp))
        self.assertFalse(res["ok"])
        self.assertNotIn("successfully rolled out", " ".join(res["logs"]))


if __name__ == "__main__":
    unittest.main()

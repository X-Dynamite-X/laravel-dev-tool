"""core/OctaneManager.sh with registry / system helpers stubbed (no sudo, no Supervisor)."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


class TestOctaneManager(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / "shop"
        self.project.mkdir()
        (self.project / "artisan").write_text("<?php\n")
        (self.project / "composer.json").write_text('{"require": {}}')
        self.calls = self.tmp / "calls.log"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_bash(self, script, path_dirs=None, fields=None):
        fields = fields or {}
        field_cases = "\n".join(f'    {k}) echo "{v}" ;;' for k, v in fields.items())
        stubs = f"""
get_project_field() {{
  case "$2" in
{field_cases}
    *) echo "" ;;
  esac
}}
get_project_php_version() {{ echo "8.4"; }}
get_project_domain() {{ echo "shop.test"; }}
default_php_version() {{ echo "8.4"; }}
resolve_php_binary() {{ echo php; }}
resolve_project_user() {{ id -un; }}
resolve_user_home() {{ echo "{self.tmp}"; }}
# Anything privileged must not run in these tests: record it instead.
require_system_access() {{ echo "require_system_access" >> "{self.calls}"; }}
sudo_cmd() {{ echo "sudo $*" >> "{self.calls}"; return 0; }}
create_nginx_proxy() {{ echo "create_nginx_proxy $*" >> "{self.calls}"; }}
update_project_record() {{ echo "update_project_record $*" >> "{self.calls}"; }}
"""
        env = {"PATH": path_dirs or "/usr/bin:/bin", "HOME": str(self.tmp)}
        cmd = f"source {REPO}/core/OctaneManager.sh\n{stubs}\n_octane_project_dir() {{ echo {self.project}; }}\n{script}"
        return subprocess.run(["/bin/bash", "-c", cmd], env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def recorded(self):
        return self.calls.read_text() if self.calls.exists() else ""

    def test_admin_port_is_always_positive(self):
        # FrankenPHP's own formula (2019 + port - 8000) is negative for 4100-4999.
        for port in (4100, 4101, 4999, 8000):
            res = self.run_bash(f"_octane_admin_port {port}")
            self.assertGreater(int(res.stdout.strip()), 0)
            self.assertNotEqual(int(res.stdout.strip()), port)

    def test_status_is_valid_json_without_sudo(self):
        res = self.run_bash("octane_status shop")
        self.assertEqual(res.returncode, 0, res.stdout)
        st = json.loads(res.stdout)
        self.assertFalse(st["enabled"])
        self.assertFalse(st["running"])
        self.assertEqual(st["port"], 80)
        self.assertIn("supervisor", st["requirements"])
        self.assertNotIn("sudo", self.recorded())

    def test_status_reports_down_when_port_closed(self):
        res = self.run_bash("octane_status shop", fields={"RUNTIME": "octane", "PORT": "1", "OCTANE_SERVER": "roadrunner"})
        st = json.loads(res.stdout)
        self.assertTrue(st["enabled"])
        self.assertFalse(st["running"])
        self.assertEqual(st["server"], "roadrunner")

    def test_enable_without_supervisor_changes_nothing(self):
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        for tool in ("grep", "sed", "head", "cat", "python3", "id"):
            found = shutil.which(tool)
            if found:
                (bin_dir / tool).symlink_to(found)
        res = self.run_bash("octane_enable shop frankenphp auto 0", path_dirs=str(bin_dir))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Supervisor is required", res.stdout)
        self.assertEqual(self.recorded(), "", "nothing privileged may run when pre-flight fails")

    def test_enable_rejects_bad_input(self):
        self.assertIn("unsupported Octane server", self.run_bash("octane_enable shop nginx").stdout)
        self.assertIn("workers must be", self.run_bash("octane_enable shop frankenphp lots").stdout)

    def test_swoole_requires_extension(self):
        res = self.run_bash("_octane_has_swoole() { return 1; }; command() { [[ $2 == supervisorctl ]] && return 0; builtin command \"$@\"; }; octane_enable shop swoole")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Swoole extension is not installed", res.stdout)
        self.assertNotIn("create_nginx_proxy", self.recorded())

    def test_fpm_version_sources(self):
        # 1. saved at enable time
        res = self.run_bash("_octane_fpm_version shop", fields={"OCTANE_PHP": "8.3"})
        self.assertEqual(res.stdout.strip(), "8.3")
        # 2. sites enabled before OCTANE_PHP existed: read the Supervisor program
        conf_dir = self.tmp / "supervisor"
        conf_dir.mkdir()
        (conf_dir / "laravel-dev-shop-octane.conf").write_text(
            "[program:laravel-dev-shop-octane]\ncommand=/usr/bin/php8.2 /srv/shop/artisan octane:start --port=4101\n")
        res = self.run_bash(f"SUPERVISOR_CONF_DIR={conf_dir}; _octane_fpm_version shop")
        self.assertEqual(res.stdout.strip(), "8.2")
        # 3. otherwise normal detection
        res = self.run_bash(f"SUPERVISOR_CONF_DIR={self.tmp}/none; _octane_fpm_version shop")
        self.assertEqual(res.stdout.strip(), "8.4")

    def test_disable_restores_the_fpm_version_octane_used(self):
        res = self.run_bash(
            'create_nginx() { echo "create_nginx $*" >> "$CALLS"; }; CALLS=' + str(self.calls) + '; octane_disable shop',
            fields={"RUNTIME": "octane", "OCTANE_PHP": "8.3"})
        self.assertEqual(res.returncode, 0, res.stdout)
        log = self.recorded()
        self.assertIn("create_nginx shop 8.3", log)
        self.assertIn("OCTANE_PHP ", log)  # cleared
        self.assertIn("RUNTIME php-fpm", log)


if __name__ == "__main__":
    unittest.main()

import subprocess
import tempfile
import unittest
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ui"))

import sites


class TestBuildAction(unittest.TestCase):
    @patch("sites.php_versions", return_value=["8.2", "8.3", "8.4"])
    def test_rejects_injection_in_site_name(self, mock_php):
        bad_names = ["a;rm -rf ~", "../x", "a b", "$(id)", "project|ls", "foo`whoami`"]
        for bad in bad_names:
            with self.assertRaises(ValueError, msg=f"Should reject bad name: {bad}"):
                sites.build_action("create", {"name": bad, "php": "8.3"})

    @patch("sites.php_versions", return_value=["8.2", "8.3", "8.4"])
    def test_rejects_unsupported_php_version(self, mock_php):
        with self.assertRaises(ValueError):
            sites.build_action("create", {"name": "valid-site", "php": "5.6"})

    @patch("sites.php_versions", return_value=["8.2", "8.3", "8.4"])
    def test_valid_create_action(self, mock_php):
        task = sites.build_action("create", {
            "name": "my-cool-site",
            "php": "8.3",
            "db": "sqlite",
            "starter": "none",
        })
        self.assertIn("my-cool-site", task["title"])
        self.assertEqual(task["site"], "my-cool-site")
        self.assertTrue(len(task["steps"]) > 0)

    @patch("sites.php_versions", return_value=["8.2", "8.3", "8.4"])
    @patch("sites.find_site")
    def test_worker_action_validation(self, mock_find, mock_php):
        mock_find.return_value = {"name": "test-site", "path": "/tmp/test-site"}
        # Valid ops: start, stop, restart
        task = sites.build_action("worker", {"name": "test-site", "op": "restart"})
        self.assertIn("Restart", task["title"])

        # Invalid op should be rejected
        with self.assertRaises(ValueError):
            sites.build_action("worker", {"name": "test-site", "op": "rm -rf /"})

    @patch("sites.php_versions", return_value=["8.2", "8.3", "8.4"])
    def test_php_install_validation(self, mock_php):
        # Valid installable version
        task = sites.build_action("php-install", {"version": "8.1"})
        self.assertIn("Install PHP 8.1", task["title"])

        task_up = sites.build_action("php-update", {"version": "8.4"})
        self.assertIn("Update PHP 8.4", task_up["title"])

        # Invalid version
        with self.assertRaises(ValueError):
            sites.build_action("php-install", {"version": "9.9"})
        with self.assertRaises(ValueError):
            sites.build_action("php-update", {"version": "9.9"})

    @patch("sites.php_versions", return_value=["8.2", "8.3", "8.4"])
    def test_isolate_validation(self, mock_php):
        task = sites.build_action("isolate", {"name": "my-site", "version": "8.3"})
        self.assertIn("Switch my-site to PHP 8.3", task["title"])

        # Uninstalled version
        with self.assertRaises(ValueError):
            sites.build_action("isolate", {"name": "my-site", "version": "7.0"})

    def test_shim_validation(self):
        task = sites.build_action("shim", {"op": "enable"})
        self.assertIn("Enable PHP CLI Shim", task["title"])

        with self.assertRaises(ValueError):
            sites.build_action("shim", {"op": "delete-all"})

    @patch("sites.php_versions", return_value=["8.2", "8.3", "8.4"])
    def test_create_with_postgresql_and_addons(self, mock_php):
        task = sites.build_action("create", {
            "name": "pgsql-app",
            "php": "8.4",
            "db": "pgsql",
            "starter": "react",
            "pest": True,
            "addons": "filament,horizon",
            "git": True,
            "boost": True,
            "using": "laravel/breeze",
        })
        self.assertEqual(task["site"], "pgsql-app")
        # Check command args
        cmd = task["steps"][0][1]
        self.assertIn("pgsql", cmd)
        self.assertIn("react", cmd)
        self.assertIn("filament,horizon", cmd)
        self.assertIn("--git", cmd)
        self.assertIn("--boost", cmd)
        self.assertIn("--using=laravel/breeze", cmd)

    def test_service_install_postgresql(self):
        task = sites.build_action("service-install", {"name": "postgresql"})
        self.assertIn("Install postgresql", task["title"])
        self.assertEqual(task["steps"][0][1][-1], "postgresql")

    def test_service_control_actions(self):
        # Test postgresql service start
        task_pg = sites.build_action("service", {"unit": "postgresql", "op": "start"})
        self.assertIn("Start postgresql", task_pg["title"])
        self.assertEqual(task_pg["steps"][0][1][-2:], ["start", "postgresql"])

        # Test postgres alias restart
        task_pg_alias = sites.build_action("service", {"unit": "postgres", "op": "restart"})
        self.assertIn("Restart postgres", task_pg_alias["title"])
        self.assertEqual(task_pg_alias["steps"][0][1][-2:], ["restart", "postgres"])

        # Test redis-server stop
        task_redis = sites.build_action("service", {"unit": "redis-server", "op": "stop"})
        self.assertIn("Stop redis-server", task_redis["title"])
        self.assertEqual(task_redis["steps"][0][1][-2:], ["stop", "redis-server"])

        # Test all services start and stop
        task_all_start = sites.build_action("services", {"op": "start"})
        self.assertIn("Start all services", task_all_start["title"])
        self.assertEqual(task_all_start["steps"][0][1][-1], "start")

        task_all_stop = sites.build_action("services", {"op": "stop"})
        self.assertIn("Stop all services", task_all_stop["title"])
        self.assertEqual(task_all_stop["steps"][0][1][-1], "stop")

        # Test invalid service action
        with self.assertRaises(ValueError):
            sites.build_action("service", {"unit": "postgresql", "op": "destroy"})

    def test_service_repair_action(self):
        task_repair_pg = sites.build_action("service-repair", {"name": "postgresql"})
        self.assertIn("Repair postgresql", task_repair_pg["title"])
        self.assertEqual(task_repair_pg["steps"][0][1][-2:], ["service-repair", "postgresql"])

        task_repair_all = sites.build_action("service-repair", {"name": "all"})
        self.assertIn("Repair all", task_repair_all["title"])
        self.assertEqual(task_repair_all["steps"][0][1][-2:], ["service-repair", "all"])

    def test_dns_action_validation(self):
        task = sites.build_action("dns", {"op": "enable"})
        self.assertIn("Enable Wildcard DNS", task["title"])
        self.assertIn("enable", task["steps"][0][1])

        with self.assertRaises(ValueError):
            sites.build_action("dns", {"op": "restart"})

    def test_park_action_validation(self):
        task = sites.build_action("park", {"op": "disable"})
        self.assertIn("Disable Parked Directories", task["title"])
        self.assertIn("disable", task["steps"][0][1])

        task_add = sites.build_action("park", {"op": "add", "path": "/home/user/Sites"})
        self.assertIn("Add Parked Directory", task_add["title"])
        self.assertIn("add", task_add["steps"][0][1])
        self.assertIn("/home/user/Sites", task_add["steps"][0][1])

        with self.assertRaises(ValueError):
            sites.build_action("park", {"op": "delete"})

    def test_proxy_and_directory_listing_action_validation(self):
        task = sites.build_action("proxy", {"name": "my-api", "url": "http://127.0.0.1:8000"})
        self.assertIn("Create Proxy", task["title"])
        self.assertEqual(task["steps"][0][1][-2:], ["my-api", "http://127.0.0.1:8000"])

        task_unproxy = sites.build_action("unproxy", {"name": "my-api"})
        self.assertIn("Remove Proxy", task_unproxy["title"])
        self.assertEqual(task_unproxy["steps"][0][1][-1], "my-api")

        task_dl = sites.build_action("directory-listing", {"name": "my-site", "value": "on"})
        self.assertIn("Directory Listing ON", task_dl["title"])
        self.assertEqual(task_dl["steps"][0][1][-2:], ["my-site", "on"])

        with self.assertRaises(ValueError):
            sites.build_action("directory-listing", {"name": "my-site", "value": "invalid"})

    def test_octane_action_validation(self):
        # Enable frankenphp
        task = sites.build_action("octane", {"name": "speed-app", "op": "enable", "server": "frankenphp", "workers": "4", "watch": True})
        self.assertIn("Enable Octane (frankenphp)", task["title"])
        self.assertEqual(task["site"], "speed-app")
        cmd = task["steps"][0][1]
        self.assertIn("enable", cmd)
        self.assertIn("frankenphp", cmd)
        self.assertIn("4", cmd)
        self.assertIn("1", cmd)

        # Reload
        task = sites.build_action("octane", {"name": "speed-app", "op": "reload"})
        self.assertIn("Reload Octane", task["title"])
        self.assertIn("reload", task["steps"][0][1])

        # Disable
        task = sites.build_action("octane", {"name": "speed-app", "op": "disable"})
        self.assertIn("Disable Octane", task["title"])
        self.assertIn("disable", task["steps"][0][1])

        # Invalid server
        with self.assertRaises(ValueError):
            sites.build_action("octane", {"name": "speed-app", "op": "enable", "server": "apache"})

        # Invalid op
        with self.assertRaises(ValueError):
            sites.build_action("octane", {"name": "speed-app", "op": "destroy"})

    def test_app_update_action(self):
        task = sites.build_action("app-update", {
            "download_url": "https://example.com/release.tar.gz",
            "sha256_url": "https://example.com/release.tar.gz.sha256",
            "latest_version": "3.5.0",
        })
        self.assertEqual(task["title"], "Update Laravel Dev Tool")
        self.assertEqual(task["steps"][0][0], "py")

    def test_service_instance_actions(self):
        task = sites.build_action("service-instance-create", {
            "type": "redis",
            "instance_name": "cache-2",
            "port": 6380,
        })
        self.assertIn("redis:cache-2", task["title"])
        self.assertEqual(task["steps"][0][1], [str(sites.CLI), "instance", "create", "redis", "cache-2", "6380"])

        task_del = sites.build_action("service-instance-delete", {
            "type": "redis",
            "instance_name": "cache-2",
        })
        self.assertIn("Delete Service Instance redis:cache-2", task_del["title"])
        self.assertEqual(task_del["steps"][0][1], [str(sites.CLI), "instance", "delete", "redis", "cache-2"])

        task_clone = sites.build_action("service-instance-clone", {
            "type": "redis",
            "source_name": "cache-2",
            "target_name": "cache-3",
            "port": 6381,
        })
        self.assertIn("redis:cache-2 -> cache-3", task_clone["title"])
        self.assertEqual(task_clone["steps"][0][1], [str(sites.CLI), "instance", "clone", "redis", "cache-2", "cache-3", "6381"])

        # Invalid type
        with self.assertRaises(ValueError):
            sites.build_action("service-instance-create", {"type": "couchdb", "instance_name": "db1", "port": 5984})

        # Invalid name
        with self.assertRaises(ValueError):
            sites.build_action("service-instance-create", {"type": "redis", "instance_name": "bad;injection", "port": 6380})

    def test_team_actions(self):
        task = sites.build_action("team-apply", {"name": "my-cool-site"})
        self.assertIn("Apply Team Config", task["title"])
        self.assertEqual(task["site"], "my-cool-site")
        self.assertEqual(task["steps"][0][1], [str(sites.CLI), "team", "apply", "my-cool-site"])

        task_exp = sites.build_action("team-export", {"name": "my-cool-site", "filename": "herd.yml"})
        self.assertIn("Export herd.yml", task_exp["title"])
        self.assertEqual(task_exp["steps"][0][1], [str(sites.CLI), "team", "export", "my-cool-site", "herd.yml"])

    def test_workspace_actions(self):
        task = sites.build_action("workspace-create", {
            "name": "my-cool-site",
            "branch": "feature/payments",
        })
        self.assertIn("feature/payments", task["title"])
        self.assertEqual(task["site"], "my-cool-site")
        self.assertEqual(task["steps"][0][1], [str(sites.CLI), "workspace", "create", "my-cool-site", "feature/payments"])

        task_clone = sites.build_action("workspace-create", {
            "name": "my-cool-site",
            "branch": "feature/payments",
            "database": "clone",
            "no_migrate": True,
        })
        self.assertEqual(task_clone["steps"][0][1], [str(sites.CLI), "workspace", "create", "my-cool-site", "feature/payments", "--database=clone", "--no-migrate"])

        task_del = sites.build_action("workspace-delete", {
            "name": "my-cool-site",
            "branch": "feature/payments",
            "keep_database": True,
        })
        self.assertIn("Delete Workspace (feature/payments)", task_del["title"])
        self.assertEqual(task_del["steps"][0][1], [str(sites.CLI), "workspace", "delete", "my-cool-site", "feature/payments", "--keep-database"])

        task_merge = sites.build_action("workspace-merge", {
            "name": "my-cool-site",
            "branch": "feature/payments",
            "target_branch": "main",
            "push": True,
        })
        self.assertIn("Merge Workspace (feature/payments)", task_merge["title"])
        self.assertEqual(task_merge["steps"][0][1], [str(sites.CLI), "workspace", "merge", "my-cool-site", "feature/payments", "main", "--push"])

    @patch("sites.php_versions", return_value=["8.2", "8.3", "8.4"])
    def test_php_jit_and_debug(self, mock_php):
        task_jit = sites.build_action("php-jit", {"version": "8.4"})
        self.assertIn("Xdebug JIT Trigger", task_jit["title"])
        self.assertEqual(task_jit["steps"][0][1], [str(sites.CLI), "php-jit", "8.4"])

        task_dbg = sites.build_action("debug-artisan", {"name": "my-cool-site", "args": "migrate"})
        self.assertIn("Debug artisan migrate", task_dbg["title"])
        self.assertEqual(task_dbg["steps"][0][1], [str(sites.CLI), "debug", "my-cool-site", "artisan", "migrate"])

        task_pool = sites.build_action("php-debug-pool", {"version": "8.4", "op": "enable"})
        self.assertIn("Enable PHP 8.4 Debug Pool", task_pool["title"])
        self.assertEqual(task_pool["steps"][0][1], [str(sites.CLI), "php-debug-pool", "8.4", "enable"])

        task_cov = sites.build_action("coverage", {"name": "my-cool-site", "args": "artisan test --filter=UserTest"})
        self.assertIn("Test Coverage (Xdebug) · my-cool-site", task_cov["title"])
        self.assertEqual(task_cov["steps"][0][1], [str(sites.CLI), "coverage", "my-cool-site", "artisan", "test", "--filter=UserTest"])

    def test_nginx_xdebug_pool_routing_templates(self):
        repo = Path(__file__).resolve().parent.parent
        tpl = (repo / "config" / "nginx-template.conf").read_text()
        park_tpl = (repo / "config" / "nginx-park-template.conf").read_text()
        nginx_mgr = (repo / "core" / "NginxManager.sh").read_text()
        php_mgr = (repo / "core" / "PHPManager.sh").read_text()

        self.assertIn("fastcgi_pass PHP_FPM_TARGET;", tpl)
        self.assertIn("fastcgi_pass PHP_FPM_TARGET;", park_tpl)
        self.assertIn("nginx_php_fpm_target()", nginx_mgr)
        self.assertIn("laravel_dev_xdebug", nginx_mgr)
        self.assertIn("php_fpm_debug_pool_enabled", php_mgr)
        self.assertIn("ensure_nginx_perf_logging", php_mgr)
        # Browser-extension cookie and the classic query trigger both route to the debug FPM.
        self.assertIn("$cookie_XDEBUG_SESSION", nginx_mgr)
        self.assertIn("$arg_XDEBUG_SESSION_START", nginx_mgr)
        # Old vhosts with a direct socket get switched to the routable variable.
        self.assertIn("nginx_route_sites_through_fpm_maps", nginx_mgr)

    def test_xdebug_debug_fpm_is_a_separate_master(self):
        """Xdebug is a zend_extension: a pool inside the regular FPM master can't load it
        alone, so the debug pool must be its own php-fpm process with an extra ini scan dir."""
        repo = Path(__file__).resolve().parent.parent
        php_mgr = (repo / "core" / "PHPManager.sh").read_text()
        self.assertIn("Environment=PHP_INI_SCAN_DIR=:$dir/conf.d", php_mgr)
        self.assertIn("--nodaemonize --fpm-config $dir/php-fpm-debug.conf", php_mgr)
        self.assertIn("zend_extension = xdebug", php_mgr)
        self.assertIn("phpdismod -v \"$version\" -s fpm xdebug", php_mgr)
        self.assertNotIn("php_admin_value[xdebug.", php_mgr)

    def test_xdebug_debug_fpm_shell_helpers(self):
        repo = Path(__file__).resolve().parent.parent
        script = (
            'set -euo pipefail; sudo_cmd(){ "$@"; }; default_php_version(){ echo 8.4; }; '
            'source core/PHPManager.sh; get_php_debug_socket 8.3; php_debug_unit 8.3; '
            'php_fpm_manage_debug_pool 8.x status 2>&1 || echo "rc=$?"'
        )
        out = subprocess.run(["bash", "-c", script], cwd=repo, capture_output=True, text=True, timeout=20).stdout
        self.assertIn("/run/laravel-dev-php8.3-debug/fpm.sock", out)
        self.assertIn("laravel-dev-php8.3-fpm-debug", out)
        self.assertIn("invalid PHP version", out)
        self.assertIn("rc=1", out)

    def test_migrated_vhosts_keep_their_php_version(self):
        """Routing a site through the FPM map must not make it fall back to the default PHP."""
        repo = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            for name, ver in (("a", "8.5"), ("b", "7.4")):
                Path(tmp, name).write_text(f"    fastcgi_pass unix:/run/php/php{ver}-fpm.sock;\n")
            script = (
                'set -euo pipefail; sudo_cmd(){ cat >/dev/null; "$@"; }; source core/NginxManager.sh; '
                "list_registered_project_names(){ printf 'a\\nb\\n'; }; default_php_version(){ echo 8.4; }; "
                f'get_nginx_config_path(){{ echo "{tmp}/$1"; }}; '
                "nginx_route_sites_through_fpm_maps; detect_project_php_version a; detect_project_php_version b; "
                f"sed -i '/php-socket/d' {tmp}/a; detect_project_php_version a"
            )
            out = subprocess.run(["bash", "-c", script], cwd=repo, capture_output=True, text=True, timeout=20)
            self.assertEqual(out.stdout.split(), ["2", "8.5", "7.4", "8.5"], out.stderr)
            self.assertIn("fastcgi_pass $laravel_dev_fpm_8_5;", Path(tmp, "a").read_text())

    def test_php_debug_pool_status_paths(self):
        with patch.object(sites.Path, "is_file", return_value=True), \
             patch.object(sites.Path, "is_socket", return_value=False):
            self.assertTrue(sites._php_debug_pool_enabled("8.4"))
            self.assertFalse(sites._php_debug_pool_running("8.4"))


if __name__ == "__main__":
    unittest.main()

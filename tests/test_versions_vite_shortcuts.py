"""Versioned service instances, Vite auto-start and system-wide shortcuts."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "ui"))

import backend  # noqa: E402
import shortcuts  # noqa: E402
import sites  # noqa: E402
import vite_watcher  # noqa: E402


def bash(script, home="/tmp"):
    return subprocess.run(["bash", "-c", f"set -uo pipefail; source core/ServiceManager.sh; {script}"],
                          cwd=REPO, capture_output=True, text=True, timeout=30, env={"PATH": "/usr/bin:/bin", "HOME": home})


class TestInstanceVersions(unittest.TestCase):
    def test_image_selection(self):
        out = bash("_instance_image redis 6.2; _instance_image postgresql 14; _instance_image mysql 8.0; _instance_image mysql 10.11").stdout
        self.assertEqual([line.rsplit("/", 1)[1] for line in out.split()], ["redis:6.2", "postgres:14", "mysql:8.0", "mariadb:10.11"])

    def test_version_match_is_by_component(self):
        out = bash("_instance_version_matches 8 8.0.1 && echo a; _instance_version_matches 8 80.1 || echo b; _instance_version_matches 8.4 8.4 && echo c").stdout
        self.assertEqual(out.split(), ["a", "b", "c"])

    def test_container_is_local_only_and_runs_as_the_user(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = bash(f"_instance_write_container_run mysql demo 3399 '{tmp}/a b' docker docker.io/library/mysql:8.0", tmp)
            self.assertEqual(res.returncode, 0, res.stderr)
            run = Path(tmp, "a b", "run.sh").read_text()
            self.assertIn("-p 127.0.0.1:3399:3306", run)
            self.assertIn("--user", run)
            self.assertEqual(subprocess.run(["bash", "-n", str(Path(tmp, "a b", "run.sh"))]).returncode, 0)

    def test_nothing_is_created_without_a_container_engine(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = bash("_instance_has_native(){ return 1; }; _instance_container_engine(){ return 1; }; "
                       "_instance_port_in_use(){ return 1; }; service_instance_create redis x 16999 5", tmp)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("Docker or Podman", res.stderr)
            self.assertFalse(Path(tmp, ".config/laravel-dev/services/redis-x").exists())

    def test_clone_receives_its_port_argument(self):
        cli = (REPO / "bin" / "laravel-dev").read_text()
        self.assertIn('service_instance_clone "${ARG2:-}" "${ARG3:-}" "${ARG4:-}" "${6:-}"', cli)

    def test_build_action_version(self):
        task = sites.build_action("service-instance-create", {"type": "mysql", "instance_name": "a", "port": 3310, "version": "8.0"})
        self.assertEqual(task["steps"][0][1][1:], ["instance", "create", "mysql", "a", "3310", "8.0"])
        for bad in ("8.0; id", "latest", "--help"):
            with self.assertRaises(ValueError):
                sites.build_action("service-instance-create", {"type": "mysql", "instance_name": "a", "port": 3310, "version": bad})


class TestVite(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)

    def test_only_sites_with_a_dev_script(self):
        (self.path / "package.json").write_text('{"scripts": {"build": "vite build"}}')
        self.assertFalse(vite_watcher.has_dev_server(str(self.path)))
        (self.path / "package.json").write_text('{"scripts": {"dev": "vite"}}')
        self.assertTrue(vite_watcher.has_dev_server(str(self.path)))

    def test_port_comes_from_vite_not_from_artisan_serve(self):
        self.assertIsNone(vite_watcher.LOCAL_URL_RE.search("Server running on [http://127.0.0.1:8000]."))
        line = vite_watcher.ANSI_RE.sub("", "\x1b[32m➜\x1b[39m  \x1b[1mLocal\x1b[22m:   \x1b[36mhttp://localhost:\x1b[1m5174\x1b[22m/")
        self.assertEqual(vite_watcher.LOCAL_URL_RE.search(line).group(1), "5174")

    def test_stale_hot_file_is_ignored(self):
        (self.path / "public").mkdir()
        (self.path / "public" / "hot").write_text("http://[::1]:5199")
        w = vite_watcher.ViteSiteWatcher(str(self.path))
        with mock.patch("vite_watcher._port_open", return_value=False):
            self.assertIsNone(w.hot_port())
        with mock.patch("vite_watcher._port_open", return_value=True):
            self.assertEqual(w.hot_port(), 5199)

    def _open(self, auto):
        b = backend.Backend.__new__(backend.Backend)
        b.prefs = {"auto_dev_sites": ["shop"] if auto else []}
        site = {"name": "shop", "path": str(self.path), "url": "http://shop.test"}
        with mock.patch("backend.sites.find_site", return_value=site), \
             mock.patch("backend.osutil.open_path", return_value=True) as opened, \
             mock.patch("vite_watcher.has_dev_server", return_value=True), \
             mock.patch("vite_watcher.ensure_vite_running", return_value={"ok": True, "ready": True}) as ensure:
            b.api_open({"target": "browser", "name": "shop"})
        opened.assert_called_once_with("http://shop.test")
        return ensure.called

    def test_opening_a_site_starts_vite_only_when_asked(self):
        self.assertTrue(self._open(True))
        self.assertFalse(self._open(False))


class TestShortcuts(unittest.TestCase):
    def test_same_keys_in_any_order(self):
        self.assertEqual(shortcuts.normalize("<Super><Alt>T"), shortcuts.normalize("<Alt><Super>t"))
        self.assertEqual(shortcuts.normalize("<Primary>x"), shortcuts.normalize("<Control>x"))

    def test_taken_keys_are_never_replaced(self):
        de = mock.Mock(bindings=lambda: {shortcuts.normalize("<Super><Alt>t"): "xterm"})
        de.name = "GNOME"
        with mock.patch("shortcuts.desktop", return_value=de):
            shortcuts.install()
            row = next(r for r in shortcuts.status()["shortcuts"] if r["id"] == "tinker")
        self.assertNotIn("tinker", [c.args[0] for c in de.add.call_args_list])
        self.assertEqual(len(de.add.call_args_list), len(shortcuts.ACTIONS) - 1)
        self.assertEqual(row["conflict"], "xterm")

    def test_unknown_desktop_lists_commands(self):
        with mock.patch("shortcuts.desktop", return_value=None):
            res = shortcuts.status()
            self.assertFalse(res["supported"])
            self.assertTrue(all("app --page=" in r["command"] for r in res["shortcuts"]))
            with self.assertRaises(OSError):
                shortcuts.install()

    def test_every_page_can_be_opened(self):
        js = (REPO / "ui" / "web" / "app.js").read_text()
        route = js[js.index("window.LD_navigateRoute"):]
        for _id, _en, _ar, _keys, page in shortcuts.ACTIONS:
            self.assertIn(f'"{page}"', route[:2000])


class TestInterfacePrefs(unittest.TestCase):
    def test_save_prefs_exists_and_its_keys_are_stored(self):
        js = (REPO / "ui" / "web" / "app.js").read_text()
        self.assertIn("function savePrefs()", js)
        keys = json.loads(re.search(r"const UI_PREFS = (\[.*?\]);", js).group(1))
        self.assertTrue(set(keys) <= set(sites.DEFAULT_PREFS))

    def test_every_call_has_a_backend_method(self):
        known = set(re.findall(r"def api_(\w+)", (REPO / "ui" / "backend.py").read_text()))
        for path in (REPO / "ui" / "web").glob("*.js"):
            for name in re.findall(r'(?:LD|GHApi)\.call\(\s*"(\w+)"|(?<![\w.])api\(\s*"(\w+)"', path.read_text()):
                self.assertIn(name[0] or name[1], known, path.name)


if __name__ == "__main__":
    unittest.main()

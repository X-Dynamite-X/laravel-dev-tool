"""Regression tests for frontend/non-Laravel app start/stop/restart and uptime probes."""
import io
import json
import re
import shutil
import socket
import sys
import tempfile
import threading
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
UI_DIR = REPO / "ui"
if str(UI_DIR) not in sys.path:
    sys.path.insert(0, str(UI_DIR))

import apps  # noqa: E402
import backend as backend_mod  # noqa: E402
import sites as sites_mod  # noqa: E402


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class _DispatchShell:
    def __init__(self):
        self.tray_refreshes = 0
        self.results = {}
        self.events = {}

    def post(self, fn, *args):
        return fn(*args)

    def eval_js(self, script):
        match = re.search(r"window\.LD\.resolve\(([^,]+),\s*(.+)\)$", script)
        if not match:
            return
        call_id = json.loads(match.group(1))
        payload = json.loads(match.group(2))
        self.results[call_id] = payload
        ev = self.events.get(call_id)
        if ev:
            ev.set()

    def choose(self, *_args, **_kwargs):
        return None

    def refresh_tray(self):
        self.tray_refreshes += 1

    def notify(self, *_args, **_kwargs):
        return None

    def is_active(self):
        return True

    @property
    def has_tray(self):
        return False


class _FakeHTTPResp:
    def __init__(self, status=200):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class TestFrontendAppLifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.shell = _DispatchShell()
        with mock.patch.object(backend_mod, "CONFIG_DIR", self.tmp / "cfg"):
            self.backend = backend_mod.Backend(self.shell)
        self.app_dir = self.tmp / "front_end"
        self.app_dir.mkdir(parents=True)
        self.procs = apps.AppProcesses(self.tmp / "runtime")

    def tearDown(self):
        self.procs.stop("front-end", str(self.app_dir))
        self.backend._watcher_stop.set()
        self.backend.workers.shutdown(wait=False)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _call_handle(self, method, params):
        call_id = f"call-{method}-{len(self.shell.results) + 1}"
        ev = threading.Event()
        self.shell.events[call_id] = ev
        self.backend.handle(json.dumps({"id": call_id, "method": method, "params": params}))
        self.assertTrue(ev.wait(timeout=5.0), f"Timed out waiting for reply to {method}")
        return self.shell.results[call_id]

    def test_handle_dispatches_app_start_stop_restart_for_nuxt_app(self):
        port = _free_port()
        fake_site = {
            "name": "front-end",
            "path": str(self.app_dir),
            "type": "nuxt",
            "linked": True,
            "process": True,
            "port": str(port),
            "command": f"{sys.executable} -m http.server {port} --bind 127.0.0.1",
            "php": "",
        }
        with mock.patch.object(backend_mod.sites, "find_site", return_value=fake_site), \
             mock.patch.object(backend_mod, "PROCESSES", self.procs), \
             mock.patch.object(backend_mod.sites, "PROCESSES", self.procs, create=True):
            res_start = self._call_handle("app_start", {"name": "front-end"})
            self.assertEqual(res_start, {"ok": True, "data": True})
            self.assertTrue(self.procs.running("front-end", str(self.app_dir)))
            self.assertEqual(self.shell.tray_refreshes, 1)

            log_res = self._call_handle("app_log", {"name": "front-end"})
            self.assertTrue(log_res["ok"])
            self.assertTrue(log_res["data"]["exists"])
            self.assertIn("http.server", log_res["data"]["text"])

            res_restart = self._call_handle("app_restart", {"name": "front-end"})
            self.assertEqual(res_restart, {"ok": True, "data": True})
            self.assertTrue(self.procs.running("front-end", str(self.app_dir)))
            self.assertEqual(self.shell.tray_refreshes, 2)

            res_stop = self._call_handle("app_stop", {"name": "front-end"})
            self.assertEqual(res_stop, {"ok": True, "data": True})
            self.assertFalse(self.procs.running("front-end", str(self.app_dir)))
            self.assertEqual(self.shell.tray_refreshes, 3)

    def test_app_start_rejects_unlinked_or_missing_port(self):
        unlinked = {
            "name": "front-end",
            "path": str(self.app_dir),
            "type": "nuxt",
            "linked": False,
            "process": True,
            "port": "4102",
        }
        with mock.patch.object(backend_mod.sites, "find_site", return_value=unlinked):
            res = self._call_handle("app_start", {"name": "front-end"})
        self.assertFalse(res["ok"])
        self.assertNotIn("Unknown method", res["error"])
        self.assertIn("linked", res["error"].lower())


class TestUptimeProbeForFrontendApps(unittest.TestCase):
    def setUp(self):
        with sites_mod._uptime_lock:
            sites_mod._uptime_status.clear()

    def tearDown(self):
        with sites_mod._uptime_lock:
            sites_mod._uptime_status.clear()

    def test_stopped_frontend_app_skips_http_probe_and_notification(self):
        with sites_mod._uptime_lock:
            sites_mod._uptime_status["front-end"] = {"up": True, "status": 200, "latency_ms": 5.0}

        stopped_nuxt = {
            "name": "front-end",
            "domain": "shopjo.test",
            "type": "nuxt",
            "linked": True,
            "process": True,
            "running": False,
        }
        with mock.patch.object(sites_mod.urllib.request, "urlopen") as m_open, \
             mock.patch.object(sites_mod.osutil, "send_desktop_notification") as m_notify:
            entry = sites_mod.check_site_uptime(stopped_nuxt)
        m_open.assert_not_called()
        m_notify.assert_not_called()
        self.assertFalse(entry["up"])
        self.assertTrue(entry.get("stopped"))

    def test_running_nuxt_app_probes_root_never_up_path(self):
        seen_urls = []

        def fake_urlopen(req, timeout=3.0):
            seen_urls.append(req.full_url)
            return _FakeHTTPResp(200)

        running_nuxt = {
            "name": "front-end",
            "domain": "shopjo.test",
            "type": "nuxt",
            "linked": True,
            "process": True,
            "running": True,
        }
        with mock.patch.object(sites_mod.urllib.request, "urlopen", side_effect=fake_urlopen):
            entry = sites_mod.check_site_uptime(running_nuxt)
        self.assertTrue(entry["up"])
        self.assertEqual(seen_urls, ["http://shopjo.test/"])

    def test_laravel_site_still_probes_up_then_root_on_404(self):
        seen_urls = []
        err_stream = io.BytesIO(b"Not Found")

        def fake_urlopen(req, timeout=3.0):
            seen_urls.append(req.full_url)
            if req.full_url.endswith("/up"):
                raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, err_stream)
            return _FakeHTTPResp(200)

        laravel_site = {
            "name": "shop",
            "domain": "shop.test",
            "type": "laravel",
            "linked": True,
            "process": False,
            "running": False,
        }
        with mock.patch.object(sites_mod.urllib.request, "urlopen", side_effect=fake_urlopen):
            entry = sites_mod.check_site_uptime(laravel_site)
        self.assertTrue(entry["up"])
        self.assertEqual(seen_urls, ["http://shop.test/up", "http://shop.test/"])


if __name__ == "__main__":
    unittest.main()

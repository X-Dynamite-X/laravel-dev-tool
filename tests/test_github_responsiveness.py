"""The GitHub section must stay usable on a slow or broken connection."""
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "ui"))

import backend  # noqa: E402
import github  # noqa: E402


class _Conn:
    """Stands in for http.client.HTTPSConnection."""
    opened = 0
    fail_next = 0
    status = 200

    def __init__(self, *_a, **_k):
        type(self).opened += 1
        self.sock = mock.Mock()

    def request(self, *_a, **_k):
        if type(self).fail_next:
            type(self).fail_next -= 1
            raise ConnectionResetError("closed by server")

    def getresponse(self):
        return mock.Mock(status=type(self).status, reason="x", headers={}, will_close=False, read=lambda: b"{}")

    def close(self):
        pass


class TestPool(unittest.TestCase):
    def setUp(self):
        _Conn.opened, _Conn.fail_next, _Conn.status = 0, 0, 200
        self.pool = github._HttpsPool()
        for target, value in (("github.http.client.HTTPSConnection", _Conn), ("github._HttpsPool._proxied", lambda _s, _h: False)):
            patcher = mock.patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def get(self, method="GET"):
        return self.pool.urlopen(urllib.request.Request("https://api.github.com/x", method=method))

    def test_connection_is_reused(self):
        self.get(); self.get(); self.get()
        self.assertEqual(_Conn.opened, 1)

    def test_stale_connection_is_retried_for_reads_only(self):
        self.get()
        _Conn.fail_next = 1
        self.assertEqual(self.get().read(), b"{}")
        _Conn.fail_next = 1
        with self.assertRaises(urllib.error.URLError):
            self.get("POST")  # repeating a write could create something twice

    def test_http_errors_keep_urllib_contract(self):
        for code in (304, 404, 500):
            _Conn.status = code
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                self.get()
            self.assertEqual(ctx.exception.code, code)
            ctx.exception.close()


class TestGit(unittest.TestCase):
    def test_git_never_hangs_and_hides_the_token(self):
        with mock.patch("github.subprocess.run", side_effect=subprocess.TimeoutExpired("git", 1)):
            self.assertEqual(github._run_git(["status"]).returncode, 124)
        with mock.patch("github.subprocess.run") as run:
            github._run_git(["push"], token="ghp_secret")
        self.assertNotIn("ghp_secret", " ".join(run.call_args.args[0]))
        self.assertEqual(run.call_args.kwargs["env"]["GIT_TERMINAL_PROMPT"], "0")

    def test_site_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            git = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True)  # noqa: E731
            git("init", "-b", "develop")
            git("remote", "add", "origin", "git@github.com:acme/next.js.git")
            client = github.GitHubClient(config_dir=Path(tmp, "cfg"))
            st = client.get_site_git_status(tmp)
            self.assertEqual((st["branch"], st["repo_full_name"], st["clean"]), ("develop", "acme/next.js", True))
            Path(tmp, "a.txt").write_text("x")
            self.assertFalse(client.get_site_git_status(tmp)["clean"])


class TestDispatch(unittest.TestCase):
    def test_network_calls_do_not_use_the_shared_workers(self):
        b = backend.Backend.__new__(backend.Backend)
        b.shell, b.workers, b.net_workers = mock.Mock(), mock.Mock(), mock.Mock()
        b.api_gh_status = b.api_sites = lambda _p: {}
        b.handle('{"id": 1, "method": "gh_status"}')
        b.handle('{"id": 2, "method": "sites"}')
        self.assertEqual((b.net_workers.submit.call_count, b.workers.submit.call_count), (1, 1))


class TestFrontend(unittest.TestCase):
    def test_tab_bar_class_matches_its_click_handler(self):
        js = (REPO / "ui" / "web" / "github.js").read_text()
        self.assertIn('<div class="gh-sub-nav">', js)
        self.assertIn('$$(".gh-sub-nav > .tab-btn[data-tab]", root)', js)

    def test_every_github_call_has_a_timeout(self):
        for name in ("github.js", "github_explorer.js"):
            self.assertEqual(re.findall(r'LD\.call\("gh_\w+', (REPO / "ui" / "web" / name).read_text()), [])

    def test_icons_exist(self):
        web = REPO / "ui" / "web"
        app = (web / "app.js").read_text()
        for path in [*web.glob("*.js"), web / "index.html"]:
            text = path.read_text()
            for ic in set(re.findall(r'icon\("([a-z0-9_-]+)"', text)) | set(re.findall(r'data-icon="([a-z0-9_-]+)"', text)):
                self.assertRegex(app, rf'(?m)^  "?{ic}"?:', f"{ic} in {path.name}")


if __name__ == "__main__":
    unittest.main()

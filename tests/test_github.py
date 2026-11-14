import base64
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
import urllib.error
import urllib.request

UI_DIR = str(Path(__file__).resolve().parent.parent / "ui")
if UI_DIR not in sys.path:
    sys.path.insert(0, UI_DIR)

from github import GitHubClient, _NoAuthRedirectHandler, _parse_link_header  # noqa: E402
from vault import VaultManager, HAS_CRYPTOGRAPHY  # noqa: E402


class _FakeHTTPResponse:
    def __init__(self, body, headers=None, status=200):
        self._body = body.encode("utf-8") if isinstance(body, str) else body
        self.headers = headers or {}
        self.status = status

    def read(self, n=-1):
        if n is None or n < 0:
            return self._body
        return self._body[:n]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestGitHubVaultAndStorage(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, "python3-cryptography not installed")
    def test_token_encrypted_and_rekeyed_with_vault_lifecycle(self):
        vault = VaultManager(self.dir)
        gh = GitHubClient(self.dir, vault=vault)

        # Save token before enabling vault
        self.assertTrue(gh.save_credentials(token="ghp_secretToken123456", username="alice"))
        raw = json.loads((self.dir / "github.json").read_text(encoding="utf-8"))
        self.assertEqual(raw["accounts"][0]["token"], "ghp_secretToken123456")

        # Enable vault -> existing token gets encrypted
        vault.set_master_key("master-pass-1", migrator=gh.rekey_secrets)
        raw_enc = json.loads((self.dir / "github.json").read_text(encoding="utf-8"))
        self.assertTrue(raw_enc["accounts"][0]["token"].startswith("enc:"))
        self.assertEqual(raw_enc["accounts"][0]["token_hint"], "ghp_...3456")
        self.assertEqual(gh.load_credentials()["token"], "ghp_secretToken123456")

        # Lock vault -> returns vault_locked status and clean error on API calls
        vault.lock()
        st = gh.get_status()
        self.assertFalse(st["configured"])
        self.assertTrue(st["vault_locked"])
        err_res = gh.list_repos()
        self.assertFalse(err_res["ok"])
        self.assertEqual(err_res["cause_category"], "vault_locked")

        # Unlock & change password -> still decrypts cleanly
        vault.unlock("master-pass-1")
        self.assertEqual(gh.load_credentials()["token"], "ghp_secretToken123456")
        vault.set_master_key("master-pass-2", old_password="master-pass-1", migrator=gh.rekey_secrets)
        vault.lock()
        vault.unlock("master-pass-2")
        self.assertEqual(gh.load_credentials()["token"], "ghp_secretToken123456")

        # Disable vault -> decrypted back to plaintext
        vault.disable_vault("master-pass-2", migrator=gh.rekey_secrets)
        raw_plain = json.loads((self.dir / "github.json").read_text(encoding="utf-8"))
        self.assertEqual(raw_plain["accounts"][0]["token"], "ghp_secretToken123456")


class TestGitHubApiOperations(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.gh = GitHubClient(self.dir)
        self.gh.save_credentials(token="ghp_testtoken123456789", username="octocat")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_parse_link_header(self):
        hdr = '<https://api.github.com/user/repos?page=2>; rel="next", <https://api.github.com/user/repos?page=7>; rel="last"'
        pages = _parse_link_header(hdr)
        self.assertEqual(pages, {"next": 2, "last": 7})

    def test_close_and_reopen_issue_honors_state(self):
        captured = []

        def fake_urlopen(req, timeout=15, context=None):
            captured.append((req.get_method(), req.full_url, json.loads(req.data.decode("utf-8"))))
            return _FakeHTTPResponse(json.dumps({"number": 42, "state": "open"}))

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res_open = self.gh.close_issue("acme", "web", 42, state="open")
            res_closed = self.gh.close_issue("acme", "web", 42, state="closed", state_reason="not_planned")

        self.assertTrue(res_open["ok"])
        self.assertTrue(res_closed["ok"])
        self.assertEqual(captured[0][0], "PATCH")
        self.assertEqual(captured[0][2], {"state": "open"})
        self.assertEqual(captured[1][2], {"state": "closed", "state_reason": "not_planned"})

    def test_etag_cache_hits_on_304(self):
        calls = []

        def fake_urlopen(req, timeout=15, context=None):
            calls.append(dict(req.header_items()))
            if len(calls) == 1:
                return _FakeHTTPResponse(
                    json.dumps([{"id": 1, "name": "app", "full_name": "octocat/app", "owner": {"login": "octocat"}}]),
                    headers={"ETag": '"etag-v1"', "Link": '<https://api.github.com/user/repos?page=2>; rel="next"'},
                )
            raise urllib.error.HTTPError(req.full_url, 304, "Not Modified", {}, io.BytesIO(b""))

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            first = self.gh.list_repos()
            second = self.gh.list_repos()

        self.assertTrue(first["ok"])
        self.assertEqual(first["pagination"]["next"], 2)
        self.assertTrue(second["ok"])
        self.assertTrue(second.get("cached"))
        self.assertEqual(calls[1].get("If-none-match"), '"etag-v1"')
        self.assertEqual(second["repos"][0]["full_name"], "octocat/app")

    def test_repo_contents_dir_file_edit_and_delete(self):
        php_code = "<?php\nreturn 'hello';\n"
        encoded = base64.b64encode(php_code.encode("utf-8")).decode("ascii")

        def fake_urlopen(req, timeout=15, context=None):
            url = req.full_url
            method = req.get_method()
            if url.endswith("/contents") and method == "GET":
                return _FakeHTTPResponse(json.dumps([
                    {"name": "README.md", "path": "README.md", "type": "file", "size": 100},
                    {"name": "app", "path": "app", "type": "dir", "size": 0},
                ]))
            if url.endswith("/contents/routes/web.php") and method == "GET":
                return _FakeHTTPResponse(json.dumps({
                    "name": "web.php", "path": "routes/web.php", "sha": "sha1",
                    "size": len(php_code), "encoding": "base64", "content": encoded,
                }))
            if url.endswith("/contents/routes/web.php") and method == "PUT":
                body = json.loads(req.data.decode("utf-8"))
                self.assertEqual(base64.b64decode(body["content"]).decode("utf-8"), php_code + "// v2\n")
                return _FakeHTTPResponse(json.dumps({"content": {"path": "routes/web.php", "sha": "sha2"}, "commit": {"sha": "c1"}}))
            if url.endswith("/contents/routes/web.php") and method == "DELETE":
                return _FakeHTTPResponse(json.dumps({"commit": {"sha": "c2"}}))
            raise AssertionError(f"Unexpected call: {method} {url}")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            d_res = self.gh.get_repo_contents("octocat", "app")
            self.assertEqual(d_res["kind"], "dir")
            self.assertEqual([e["name"] for e in d_res["entries"]], ["app", "README.md"])

            f_res = self.gh.get_repo_contents("octocat", "app", "routes/web.php")
            self.assertEqual(f_res["kind"], "file")
            self.assertEqual(f_res["content"], php_code)

            u_res = self.gh.update_or_create_file("octocat", "app", "routes/web.php", php_code + "// v2\n", "Update route", branch="main", sha="sha1")
            self.assertTrue(u_res["ok"])
            self.assertEqual(u_res["sha"], "sha2")

            del_res = self.gh.delete_file("octocat", "app", "routes/web.php", "Delete route", sha="sha2", branch="main")
            self.assertTrue(del_res["ok"])
            self.assertEqual(del_res["commit_sha"], "c2")

    def test_no_auth_redirect_handler_strips_authorization_on_job_logs(self):
        handler = _NoAuthRedirectHandler()
        orig_req = urllib.request.Request(
            "https://api.github.com/repos/a/b/actions/jobs/1/logs",
            headers={"Authorization": "Bearer secret-pat", "User-Agent": "Test"},
        )
        redirected = handler.redirect_request(
            orig_req, None, 302, "Found", {}, "https://pipelines.actions.githubusercontent.com/log.txt?sig=1"
        )
        self.assertNotIn("Authorization", redirected.headers)
        self.assertNotIn("Authorization", redirected.unredirected_hdrs)

    def test_pr_reviews_comments_compare_search_notifications_gists_and_events(self):
        def fake_urlopen(req, timeout=15, context=None):
            u = req.full_url
            m = req.get_method()
            if "/pulls/5/files" in u:
                return _FakeHTTPResponse(json.dumps([{"filename": "a.php", "status": "modified", "additions": 1, "deletions": 0, "patch": "@@ -1 +1 @@\n+hi"}]))
            if "/pulls/5/reviews" in u and m == "POST":
                body = json.loads(req.data.decode("utf-8"))
                self.assertEqual(body["event"], "APPROVE")
                return _FakeHTTPResponse(json.dumps({"id": 99, "state": "APPROVED"}))
            if "/compare/main...feat" in u:
                return _FakeHTTPResponse(json.dumps({"status": "ahead", "ahead_by": 1, "behind_by": 0, "commits": [], "files": []}))
            if "/search/code" in u:
                return _FakeHTTPResponse(json.dumps({"total_count": 1, "items": [{"name": "User.php", "path": "app/Models/User.php", "repository": {"full_name": "octocat/app"}, "text_matches": [{"fragment": "class User"}]}]}))
            if u.endswith("/gists") and m == "POST":
                return _FakeHTTPResponse(json.dumps({"id": "g1", "html_url": "https://gist.github.com/g1"}))
            if "/notifications?" in u:
                return _FakeHTTPResponse(json.dumps([{"id": "t1", "unread": True, "reason": "mention", "subject": {"title": "Fix bug", "type": "Issue", "url": "https://api.github.com/repos/o/r/issues/7"}, "repository": {"full_name": "o/r"}}]))
            if "/received_events" in u:
                return _FakeHTTPResponse(json.dumps([{"id": "e1", "type": "PushEvent", "actor": {"login": "octocat"}, "repo": {"name": "octocat/app"}, "payload": {"ref": "refs/heads/main", "size": 2}}]))
            raise AssertionError(f"Unexpected request: {m} {u}")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            files_res = self.gh.list_pull_files("octocat", "app", 5)
            self.assertEqual(files_res["files"][0]["filename"], "a.php")

            rev_res = self.gh.create_pull_review("octocat", "app", 5, event="APPROVE", body="LGTM")
            self.assertEqual(rev_res["state"], "APPROVED")

            cmp_res = self.gh.compare_refs("octocat", "app", "main", "feat")
            self.assertEqual(cmp_res["ahead_by"], 1)

            srch = self.gh.search_github("code", "class User")
            self.assertEqual(srch["items"][0]["text_matches"], ["class User"])

            gist = self.gh.create_gist({"test.php": "<?php echo 1;"}, description="Snippet")
            self.assertEqual(gist["id"], "g1")

            notifs = self.gh.list_notifications()
            self.assertEqual(notifs["notifications"][0]["subject_number"], 7)

            evs = self.gh.list_user_events("octocat")
            self.assertIn("pushed 2 commit(s) to main", evs["events"][0]["summary"])


if __name__ == "__main__":
    unittest.main()

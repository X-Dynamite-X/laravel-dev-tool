"""Pictures inside a repository's Markdown: they must load from the repository, with the token."""
import base64
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "ui"))

import github  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


class TestRepoImage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.gh = github.GitHubClient(config_dir=Path(tmp.name))
        self.gh._get_token_and_error = lambda *_a: ("secret-token", None)
        self.requests = []

    def fetch(self, body, path="docs/images/a b.png", ref="feature/x"):
        def opened(req, timeout=0):
            self.requests.append(req)
            if isinstance(body, Exception):
                raise body
            return io.BytesIO(body)

        with mock.patch("github.urllib.request.build_opener", return_value=mock.Mock(open=opened)):
            return self.gh.get_repo_image("me", "private", path, ref)

    def test_png_becomes_a_data_uri(self):
        res = self.fetch(PNG)
        self.assertTrue(res["ok"], res)
        self.assertEqual(res["data_uri"], "data:image/png;base64," + base64.b64encode(PNG).decode())
        req = self.requests[0]
        self.assertEqual(req.full_url, "https://api.github.com/repos/me/private/contents/docs/images/a%20b.png?ref=feature%2Fx")
        self.assertEqual(req.get_header("Authorization"), "Bearer secret-token")
        self.assertIn("raw", req.get_header("Accept"))

    def test_type_comes_from_the_bytes(self):
        self.assertEqual(self.fetch(b"<?xml version='1.0'?>\n<svg xmlns='x'></svg>")["mime"], "image/svg+xml")
        self.assertEqual(self.fetch(b"GIF89a....")["mime"], "image/gif")
        self.assertFalse(self.fetch(b"<html><script>alert(1)</script></html>")["ok"])
        self.assertFalse(self.fetch(b'[{"name": "a directory"}]')["ok"])

    def test_too_large_missing_and_empty(self):
        with mock.patch.object(github.GitHubClient, "MAX_IMAGE_BYTES", 10):
            self.assertIn("too large", self.fetch(PNG)["error"])
        gone = urllib.error.HTTPError("u", 404, "Not Found", {}, io.BytesIO(b"{}"))
        self.assertEqual(self.fetch(gone)["status_code"], 404)
        self.assertFalse(self.fetch(PNG, path="")["ok"])


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class TestRepoTarget(unittest.TestCase):
    """repoTarget() decides where a URL in a Markdown file leads."""

    def target(self, url, file="README.md", ref="main"):
        src = (REPO / "ui/web/github_explorer.js").read_text()
        start = src.index("  function repoTarget(")
        end = src.index("\n  }\n", start) + 4
        base = json.dumps({"full": "me/app", "ref": ref, "file": file})
        script = f"{src[start:end]}\nconsole.log(JSON.stringify(repoTarget({json.dumps(url)}, {base})))"
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        return json.loads(out.stdout)

    def test_relative(self):
        for url, file, want in (
            ("docs/a.png", "README.md", "docs/a.png"),
            ("./a%20b.png?raw=true", "docs/x/README.md", "docs/x/a b.png"),
            ("../img/a.png", "docs/README.md", "img/a.png"),
            ("/img/a.png", "docs/README.md", "img/a.png"),
            ("../../../../etc/passwd", "docs/README.md", "etc/passwd"),
        ):
            self.assertEqual(self.target(url, file), {"path": want, "ref": "main"}, url)

    def test_absolute_address_of_the_same_repository(self):
        for url in ("https://raw.githubusercontent.com/me/app/main/a/b.png", "https://github.com/Me/App/blob/main/a/b.png?raw=true",
                    "https://github.com/me/app/raw/refs/heads/main/a/b.png"):
            self.assertEqual(self.target(url), {"path": "a/b.png", "ref": "main"}, url)
        self.assertEqual(self.target("https://github.com/me/app/raw/feature/x/a.png", ref="feature/x"), {"path": "a.png", "ref": "feature/x"})
        self.assertEqual(self.target("https://github.com/me/app/raw/v1/a.png"), {"path": "a.png", "ref": "v1"})

    def test_elsewhere(self):
        for url in ("https://camo.githubusercontent.com/x/y", "https://raw.githubusercontent.com/other/app/main/a.png",
                    "data:image/png;base64,AA", "//cdn.example.com/a.png", "#install", "mailto:a@example.com", ""):
            self.assertIsNone(self.target(url), url)


if __name__ == "__main__":
    unittest.main()

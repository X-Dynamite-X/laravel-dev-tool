"""Runs the real core/WorkspaceManager.sh functions against a throwaway git repo.

PATH is restricted to a handful of tools (no nginx, no sudo), so only the git / file
handling runs - nothing touches /etc.
"""
import os
import sys
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TOOLS = ["git", "cp", "ln", "sed", "mkdir", "tr", "python3", "basename", "dirname",
         "readlink", "grep", "cat", "rm", "env", "bash", "printf", "getent", "ls", "head"]

STUBS = """
get_project_path() { echo "$PROJECT_DIR"; }
get_project_domain() { echo "shop.test"; }
get_project_php_version() { echo "8.3"; }
get_php_socket() { echo "/run/php/php8.3-fpm.sock"; }
ensure_git_repository() { :; }
require_system_access() { return 1; }
sudo_cmd() { return 1; }
remove_nginx_site() { :; }
"""


class TestWorkspaceManager(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / "shop"
        self.project.mkdir()
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for tool in TOOLS:
            # A pyenv shim can't resolve a version once HOME points at the temp dir: link the real interpreter.
            found = sys.executable if tool == "python3" else shutil.which(tool)
            if found:
                (self.bin / tool).symlink_to(found)

        def git(*args):
            subprocess.run(["git", "-C", str(self.project), *args], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        git("init", "-b", "main")
        git("config", "user.email", "t@example.com")
        git("config", "user.name", "T")
        (self.project / "artisan").write_text("<?php\n")
        (self.project / "public").mkdir()
        (self.project / "public" / "index.php").write_text("<?php\n")
        (self.project / ".gitignore").write_text("/vendor\n.env\n")
        git("add", ".")
        git("commit", "-m", "init")

        # Untracked, like a real checkout
        (self.project / ".env").write_text("APP_NAME=Shop\nAPP_URL=http://shop.test\n")
        autoload_dir = self.project / "vendor" / "composer"
        autoload_dir.mkdir(parents=True)
        (autoload_dir / "autoload_psr4.php").write_text("<?php $vendorDir = dirname(__DIR__);\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_ws(self, script):
        env = {"PATH": str(self.bin), "HOME": str(self.tmp), "PROJECT_DIR": str(self.project),
               "SSL_CERT_DIR": str(self.tmp / "ssl")}
        cmd = f"source {REPO}/core/WorkspaceManager.sh\n{STUBS}\n{script}"
        return subprocess.run([shutil.which("bash"), "-c", cmd], env=env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def test_create_copies_vendor_and_excludes_worktrees(self):
        res = self.run_ws("workspace_create shop feature/auth")
        self.assertEqual(res.returncode, 0, res.stdout)
        wt = self.project / ".worktrees" / "feature-auth"
        self.assertTrue(wt.is_dir())

        # vendor must be a real directory (a symlink makes PHP autoload from the main checkout)
        self.assertTrue((wt / "vendor").is_dir())
        self.assertFalse((wt / "vendor").is_symlink())
        self.assertTrue((wt / "vendor" / "composer" / "autoload_psr4.php").is_file())

        self.assertIn("APP_URL=http://feature-auth.shop.test", (wt / ".env").read_text())

        exclude = (self.project / ".git" / "info" / "exclude").read_text()
        self.assertIn("/.worktrees/", exclude)
        status = subprocess.check_output(["git", "-C", str(self.project), "status", "--porcelain"], text=True)
        self.assertNotIn(".worktrees", status)

        # Running it twice does not duplicate the exclude entry
        self.run_ws("workspace_exclude_dir \"$PROJECT_DIR\"")
        exclude = (self.project / ".git" / "info" / "exclude").read_text()
        self.assertEqual(exclude.count("/.worktrees/"), 1)

    def test_https_app_url_when_project_has_certificate(self):
        ssl = self.tmp / "ssl"
        ssl.mkdir()
        (ssl / "shop.test.pem").write_text("cert")
        (ssl / "shop.test-key.pem").write_text("key")
        res = self.run_ws("workspace_create shop feature/pay")
        self.assertEqual(res.returncode, 0, res.stdout)
        env = (self.project / ".worktrees" / "feature-pay" / ".env").read_text()
        self.assertIn("APP_URL=https://feature-pay.shop.test", env)

    def test_list_and_delete(self):
        self.assertEqual(self.run_ws("workspace_create shop feature/auth").returncode, 0)
        res = self.run_ws("workspace_list shop")
        self.assertIn('"subdomain": "feature-auth.shop.test"', res.stdout)

        res = self.run_ws("workspace_delete shop feature/auth")
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertFalse((self.project / ".worktrees" / "feature-auth").exists())

    def test_delete_rejects_empty_branch_name(self):
        self.assertEqual(self.run_ws("workspace_create shop feature/auth").returncode, 0)
        res = self.run_ws("workspace_delete shop '///'")
        self.assertNotEqual(res.returncode, 0)
        # Other workspaces must survive
        self.assertTrue((self.project / ".worktrees" / "feature-auth").is_dir())

    def test_missing_arguments_print_usage(self):
        res = self.run_ws("workspace_create shop")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Usage:", res.stdout)


if __name__ == "__main__":
    unittest.main()

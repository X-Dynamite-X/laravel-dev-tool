import unittest
import subprocess
import os
import tempfile
import shutil
import sys
from pathlib import Path

# ui/workspaces.py imports its siblings (envfile) as top-level modules.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ui"))

from ui.workspaces import (
    load_workspace_config,
    prepare_workspace_env,
    setup_workspace_database,
    drop_workspace_database,
    copy_configured_files,
    run_workspace_hook,
    workspace_merge,
    sanitize_branch_name,
)


class TestWorkspaces(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.project_path = Path(self.test_dir)
        # Initialize a git repo in test_dir
        subprocess.run(["git", "-C", self.test_dir, "init", "-b", "main"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["git", "-C", self.test_dir, "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", self.test_dir, "config", "user.name", "Test User"], check=True)

        # Create initial commit
        test_file = self.project_path / "README.md"
        test_file.write_text("# Hello Workspaces\n")
        (self.project_path / ".env").write_text("APP_NAME=MyShop\nAPP_URL=http://shop.test\nDB_CONNECTION=sqlite\nDB_DATABASE=database/database.sqlite\n")
        (self.project_path / "database").mkdir()
        (self.project_path / "database" / "database.sqlite").write_text("dummy-sqlite-data")

        subprocess.run(["git", "-C", self.test_dir, "add", "."], check=True)
        subprocess.run(["git", "-C", self.test_dir, "commit", "-m", "initial commit"], check=True, stdout=subprocess.DEVNULL)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_worktree_creation_and_listing(self):
        worktrees_dir = os.path.join(self.test_dir, ".worktrees")
        os.makedirs(worktrees_dir, exist_ok=True)
        branch_wt = os.path.join(worktrees_dir, "feature-auth")

        subprocess.run(["git", "-C", self.test_dir, "worktree", "add", "-b", "feature/auth", branch_wt], check=True, stdout=subprocess.DEVNULL)
        self.assertTrue(os.path.isdir(branch_wt))

        # Check git worktree list
        out = subprocess.check_output(["git", "-C", self.test_dir, "worktree", "list", "--porcelain"], text=True)
        self.assertIn("feature-auth", out)
        self.assertIn("feature/auth", out)

    def test_load_workspace_config(self):
        yml_file = self.project_path / "laravel-dev.yml"
        yml_file.write_text("""
workspaces:
  database: clone
  migrate: false
  copy:
    - extra.json
  env:
    CUSTOM_BRANCH: "{{branch}}"
""")
        cfg = load_workspace_config(self.project_path)
        self.assertEqual(cfg["database"], "clone")
        self.assertFalse(cfg["migrate"])
        self.assertIn("extra.json", cfg["copy"])
        self.assertEqual(cfg["env"].get("CUSTOM_BRANCH"), "{{branch}}")

    def test_load_workspace_config_fallback_without_pyyaml(self):
        from unittest.mock import patch

        yml_file = self.project_path / "laravel-dev.yml"
        yml_file.write_text("""
workspaces:
  database: clone
  migrate: false
  copy:
    - extra.json
  env:
    CUSTOM_BRANCH: "{{branch}}"
""")
        with patch.dict(sys.modules, {"yaml": None}):
            cfg = load_workspace_config(self.project_path)
        self.assertEqual(cfg["database"], "clone")
        self.assertFalse(cfg["migrate"])
        self.assertIn("extra.json", cfg["copy"])
        self.assertEqual(cfg["env"].get("CUSTOM_BRANCH"), "{{branch}}")

    def test_prepare_workspace_env(self):
        wt_dir = self.project_path / ".worktrees" / "feature-auth"
        wt_dir.mkdir(parents=True)
        res = prepare_workspace_env(
            self.project_path,
            wt_dir,
            "feature/auth",
            "shop.test",
            scheme="https",
            db_mode="clone",
            custom_env={"BRANCH_NAME": "{{branch}}", "SUBDOMAIN": "{{domain}}"},
        )
        self.assertEqual(res.get("APP_URL"), "https://feature-auth.shop.test")
        # Like Herd: only values that exist and point at the parent domain change.
        self.assertNotIn("SESSION_DOMAIN", res)
        self.assertNotIn("SANCTUM_STATEFUL_DOMAINS", res)
        (self.project_path / ".env").write_text("APP_URL=http://shop.test\nSESSION_DOMAIN=shop.test\n"
                                                "SANCTUM_STATEFUL_DOMAINS=localhost:3000,shop.test\n")
        res = prepare_workspace_env(self.project_path, wt_dir, "feature/auth", "shop.test", scheme="https")
        self.assertEqual(res.get("SESSION_DOMAIN"), "feature-auth.shop.test")
        self.assertEqual(res.get("SANCTUM_STATEFUL_DOMAINS"), "localhost:3000,feature-auth.shop.test")
        (self.project_path / ".env").write_text("SESSION_DOMAIN=.shop.test\n")
        res = prepare_workspace_env(self.project_path, wt_dir, "feature/auth", "shop.test")
        self.assertEqual(res.get("SESSION_DOMAIN"), ".shop.test", "a leading-dot value already covers the workspace")
        res = prepare_workspace_env(self.project_path, wt_dir, "feature/auth", "shop.test", scheme="https",
                                    custom_env={"BRANCH_NAME": "{{branch}}", "SUBDOMAIN": "{{domain}}"})
        self.assertEqual(res.get("BRANCH_NAME"), "feature/auth")
        self.assertEqual(res.get("SUBDOMAIN"), "feature-auth.shop.test")

        env_file_text = (wt_dir / ".env").read_text()
        self.assertIn("APP_URL=https://feature-auth.shop.test", env_file_text)

    def test_setup_workspace_database_sqlite_clone_and_drop(self):
        wt_dir = self.project_path / ".worktrees" / "feature-auth"
        wt_dir.mkdir(parents=True)
        parent_dict = {"DB_CONNECTION": "sqlite", "DB_DATABASE": "database/database.sqlite"}
        wt_dict = {"DB_CONNECTION": "sqlite", "DB_DATABASE": "database/database_feature_auth.sqlite"}

        # Clone
        ok, msg = setup_workspace_database(parent_dict, wt_dict, "clone", self.project_path, wt_dir)
        self.assertTrue(ok)
        cloned_file = wt_dir / "database" / "database_feature_auth.sqlite"
        self.assertTrue(cloned_file.is_file())
        self.assertEqual(cloned_file.read_text(), "dummy-sqlite-data")

        # Drop
        ok, msg = drop_workspace_database(parent_dict, wt_dict, wt_dir)
        self.assertTrue(ok)
        self.assertFalse(cloned_file.is_file())

    def test_copy_configured_files(self):
        wt_dir = self.project_path / ".worktrees" / "feature-auth"
        wt_dir.mkdir(parents=True)
        (self.project_path / "extra.conf").write_text("config_data=1")
        copied = copy_configured_files(self.project_path, wt_dir, ["extra.conf"])
        self.assertIn("extra.conf", copied)
        self.assertTrue((wt_dir / "extra.conf").is_file())
        self.assertEqual((wt_dir / "extra.conf").read_text(), "config_data=1")

    def test_run_workspace_hook(self):
        wt_dir = self.project_path / ".worktrees" / "feature-auth"
        wt_dir.mkdir(parents=True)
        code, out = run_workspace_hook("touch hook_created.txt", wt_dir)
        self.assertEqual(code, 0)
        self.assertTrue((wt_dir / "hook_created.txt").is_file())

    def test_workspace_merge(self):
        # Create a branch and add a commit
        subprocess.run(["git", "-C", self.test_dir, "checkout", "-b", "feature/awesome"], check=True, stdout=subprocess.DEVNULL)
        (self.project_path / "awesome.txt").write_text("awesome feature")
        subprocess.run(["git", "-C", self.test_dir, "add", "."], check=True)
        subprocess.run(["git", "-C", self.test_dir, "commit", "-m", "awesome commit"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["git", "-C", self.test_dir, "checkout", "main"], check=True, stdout=subprocess.DEVNULL)

        res = workspace_merge(self.project_path, "feature/awesome", target_branch="main")
        self.assertTrue(res["ok"])
        self.assertEqual(res["merged_into"], "main")
        self.assertTrue((self.project_path / "awesome.txt").is_file())


if __name__ == "__main__":
    unittest.main()

import unittest
import subprocess
import os
import tempfile
import shutil


class TestWorkspaces(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        # Initialize a git repo in test_dir
        subprocess.run(["git", "-C", self.test_dir, "init"], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["git", "-C", self.test_dir, "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", self.test_dir, "config", "user.name", "Test User"], check=True)

        # Create initial commit
        test_file = os.path.join(self.test_dir, "README.md")
        with open(test_file, "w") as f:
            f.write("# Hello Workspaces\n")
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


if __name__ == "__main__":
    unittest.main()

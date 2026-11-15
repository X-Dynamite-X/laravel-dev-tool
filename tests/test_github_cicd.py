import base64
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

UI_DIR = str(Path(__file__).resolve().parent.parent / "ui")
if UI_DIR not in sys.path:
    sys.path.insert(0, UI_DIR)

import backend as backend_mod  # noqa: E402
from github import GitHubClient  # noqa: E402

try:
    from nacl import public as nacl_public  # type: ignore
    HAS_PYNACL = True
except ImportError:
    HAS_PYNACL = False


class TestGitHubCicdAndEnvKeys(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.gh = GitHubClient(self.tmp)
        self.gh.save_credentials(token="ghp_testtoken1234567890", username="octocat")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_validate_env_key_name(self):
        self.assertEqual(GitHubClient._validate_env_key_name("VPS_HOST"), "VPS_HOST")
        with self.assertRaises(ValueError):
            GitHubClient._validate_env_key_name("123BAD")
        with self.assertRaises(ValueError):
            GitHubClient._validate_env_key_name("GITHUB_TOKEN")

    @unittest.skipUnless(HAS_PYNACL, "PyNaCl (python3-nacl) not installed")
    def test_seal_secret_roundtrip_libsodium(self):
        priv = nacl_public.PrivateKey.generate()
        pub_b64 = base64.b64encode(bytes(priv.public_key)).decode("ascii")
        sealed_b64 = GitHubClient._seal_secret(pub_b64, "super-secret-deploy-key")
        decrypted = nacl_public.SealedBox(priv).decrypt(base64.b64decode(sealed_b64)).decode("utf-8")
        self.assertEqual(decrypted, "super-secret-deploy-key")

    def test_capabilities_matrix(self):
        # 1. Read-only repo
        with mock.patch.object(self.gh, "get_repo", return_value={"ok": True, "repo": {"permissions": {"pull": True, "push": False, "admin": False}}}), \
             mock.patch.object(self.gh, "get_status", return_value={"configured": True, "scopes": ["repo", "workflow"]}):
            caps = self.gh.get_repo_capabilities("octo", "readrepo")
        self.assertEqual(caps["role"], "read")
        self.assertFalse(caps["can_push_code"])
        self.assertFalse(caps["can_manage_secrets"])
        self.assertIn("read-only", caps["read_only_reason"].lower())

        # 2. Classic token with admin role but missing `workflow` scope
        with mock.patch.object(self.gh, "get_repo", return_value={"ok": True, "repo": {"permissions": {"admin": True, "push": True}}}), \
             mock.patch.object(self.gh, "get_status", return_value={"configured": True, "scopes": ["repo"]}), \
             mock.patch.object(self.gh, "_request", return_value={"ok": True, "data": {"secrets": [], "variables": []}}):
            caps = self.gh.get_repo_capabilities("octo", "myrepo")
        self.assertEqual(caps["role"], "admin")
        self.assertTrue(caps["can_manage_secrets"])
        self.assertFalse(caps["can_edit_workflows"])
        self.assertIn("workflow", caps["missing_scopes"])

        # 3. Admin with full scopes -> full access
        with mock.patch.object(self.gh, "get_repo", return_value={"ok": True, "repo": {"permissions": {"admin": True, "push": True}}}), \
             mock.patch.object(self.gh, "get_status", return_value={"configured": True, "scopes": ["repo", "workflow"]}), \
             mock.patch.object(self.gh, "_request", return_value={"ok": True, "data": {"secrets": [], "variables": []}}):
            caps = self.gh.get_repo_capabilities("octo", "myrepo")
        self.assertTrue(caps["can_manage_secrets"])
        self.assertTrue(caps["can_manage_variables"])
        self.assertTrue(caps["can_edit_workflows"])
        self.assertTrue(caps["can_manage_environments"])
        self.assertEqual(caps["read_only_reason"], "")

    def test_workflow_yaml_generation_all_stacks(self):
        for stack in ("laravel", "node_ssr", "static", "python", "docker"):
            yml_up = self.gh.build_cicd_workflow_yaml(
                stack=stack, branch="main", strategy="ci_build_upload", environment="production", health_path="/up"
            )
            self.assertIn("environment: production", yml_up)
            self.assertIn("VPS_SSH_KEY", yml_up)
            self.assertIn("DEPLOY_PATH", yml_up)

            yml_pull = self.gh.build_cicd_workflow_yaml(
                stack=stack, branch="main", strategy="vps_git_pull", environment="", health_path="/"
            )
            self.assertIn("git clone --depth 1", yml_pull)
            self.assertIn("VPS_HOST", yml_pull)

    def test_backend_bulk_env_and_one_click_vps_bind(self):
        b = object.__new__(backend_mod.Backend)
        b.gh = self.gh
        b.remote = mock.MagicMock()
        b.remote.get.return_value = {"id": "prod1", "name": "Prod VPS", "host": "203.0.113.50", "user": "deploy", "port": "2222"}
        b.remote.authorized_keys_add.return_value = True
        b.remote.run.return_value = (0, "", "")

        # Bulk parse + import
        parsed = b.api_gh_env_bulk_parse({"env_text": "APP_NAME=Demo\nDB_PASSWORD=topsecret\nSTRIPE_KEY=sk_123\n"})
        self.assertTrue(parsed["ok"])
        kinds = {it["key"]: it["kind"] for it in parsed["items"]}
        self.assertEqual(kinds, {"APP_NAME": "variable", "DB_PASSWORD": "secret", "STRIPE_KEY": "secret"})

        with mock.patch.object(self.gh, "upsert_environment", return_value={"ok": True}), \
             mock.patch.object(self.gh, "upsert_repo_secret", return_value={"ok": True}) as m_sec, \
             mock.patch.object(self.gh, "upsert_repo_variable", return_value={"ok": True}) as m_var:
            imp = b.api_gh_env_bulk_import({"owner": "octo", "repo": "demo", "env": "production", "items": parsed["items"]})
        self.assertTrue(imp["ok"])
        self.assertEqual(set(imp["secrets_saved"]), {"DB_PASSWORD", "STRIPE_KEY"})
        self.assertEqual(imp["variables_saved"], ["APP_NAME"])
        self.assertEqual(m_sec.call_count, 2)
        self.assertEqual(m_var.call_count, 1)

        # 1-Click Bind GitHub Repo to VPS
        with mock.patch.object(backend_mod, "CONFIG_DIR", self.tmp), \
             mock.patch.object(self.gh, "get_repo_capabilities", return_value={
                 "ok": True, "can_manage_secrets": True, "can_edit_workflows": True,
             }), \
             mock.patch.object(self.gh, "upsert_environment", return_value={"ok": True}), \
             mock.patch.object(self.gh, "upsert_repo_secret", return_value={"ok": True}) as mock_sec, \
             mock.patch.object(self.gh, "upsert_repo_variable", return_value={"ok": True}) as mock_var, \
             mock.patch.object(self.gh, "get_repo_contents", return_value={"ok": False}), \
             mock.patch.object(self.gh, "update_or_create_file", return_value={"ok": True, "commit_sha": "abc123", "html_url": "https://github.com/octo/demo/blob/main/.github/workflows/laravel-dev-deploy.yml"}):
            res = b.api_gh_vps_bind({
                "owner": "octo",
                "repo": "demo",
                "server_id": "prod1",
                "domain": "demo.example.com",
                "deploy_path": "/var/www/demo.example.com",
                "stack": "node_ssr",
                "branch": "main",
                "port": 3000,
                "strategy": "ci_build_upload",
                "environment": "production",
            })

        self.assertTrue(res["ok"])
        self.assertEqual(res["commit_sha"], "abc123")
        self.assertEqual(res["vps_host"], "203.0.113.50")
        b.remote.authorized_keys_add.assert_called_once()
        secret_names = {call.args[2] for call in mock_sec.call_args_list}
        self.assertEqual(secret_names, {"VPS_HOST", "VPS_USER", "VPS_PORT", "VPS_SSH_KEY"})
        var_names = {call.args[2] for call in mock_var.call_args_list}
        self.assertTrue({"DEPLOY_PATH", "APP_DOMAIN", "APP_STACK", "PORT", "HEALTH_CHECK_URL"}.issubset(var_names))


if __name__ == "__main__":
    unittest.main()

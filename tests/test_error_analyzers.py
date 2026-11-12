import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ui"))

from github import analyze_gh_error
from cloudflare import analyze_cf_error


class TestErrorAnalyzers(unittest.TestCase):
    def test_github_bad_credentials(self):
        diag = analyze_gh_error("Bad credentials", status_code=401)
        self.assertEqual(diag["category"], "bad_credentials")
        self.assertIn("Invalid or Expired", diag["title"])
        self.assertIn("غير صالح", diag["title_ar"])
        self.assertTrue(diag["url"].startswith("https://github.com/settings/tokens"))
        self.assertIn("repo", diag["required_perm"])

    def test_github_rate_limit(self):
        diag = analyze_gh_error("API rate limit exceeded", status_code=403)
        self.assertEqual(diag["category"], "rate_limited")
        self.assertIn("Rate Limit Exceeded", diag["title"])
        self.assertIn("تجاوز", diag["title_ar"])

    def test_github_missing_scopes(self):
        diag = analyze_gh_error("Resource not accessible by personal access token", status_code=403, endpoint="/repos")
        self.assertIn("title_ar", diag)
        self.assertIn("action_ar", diag)
        self.assertTrue(len(diag["title_ar"]) > 0)

    def test_cloudflare_r2_not_enabled(self):
        diag = analyze_cf_error("Please enable R2 through the Cloudflare Dashboard", error_code=10042, account_id="acc123")
        self.assertEqual(diag["category"], "service_inactive")
        self.assertIn("R2 Activation Required", diag["title"])
        self.assertIn("تفعيل خدمة R2", diag["title_ar"])
        self.assertIn("r2", diag["url"])

    def test_cloudflare_missing_dns_perm(self):
        diag = analyze_cf_error("Actor does not have permission", status_code=403, endpoint="/zones/123/dns_records")
        self.assertEqual(diag["category"], "missing_permission")
        self.assertIn("DNS > Edit", diag["required_perm"])
        self.assertIn("title_ar", diag)
        self.assertIn("صلاحية", diag["action_ar"])


if __name__ == "__main__":
    unittest.main()

import unittest
import sys
from pathlib import Path

# Ensure ui is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ui"))

import envfile


class TestEnvfile(unittest.TestCase):
    def test_parse_simple(self):
        content = "APP_NAME=LaravelDev\nAPP_ENV=local\n# Comment\nAPP_KEY=base64:abcd==\n"
        parsed = envfile.to_dict(content)
        self.assertEqual(parsed.get("APP_NAME"), "LaravelDev")
        self.assertEqual(parsed.get("APP_ENV"), "local")
        self.assertEqual(parsed.get("APP_KEY"), "base64:abcd==")

    def test_parse_quotes_and_comments(self):
        content = (
            'DB_DATABASE="my_db" # inline comment\n'
            "DB_PASSWORD='secret#pass'\n"
            'APP_URL=https://my-site.test\n'
        )
        parsed = envfile.to_dict(content)
        self.assertEqual(parsed.get("DB_DATABASE"), "my_db")
        self.assertEqual(parsed.get("DB_PASSWORD"), "secret#pass")
        self.assertEqual(parsed.get("APP_URL"), "https://my-site.test")

    def test_apply_updates_preserving_structure(self):
        original = (
            "# Main Settings\n"
            "APP_NAME=OldName\n"
            "APP_ENV=local\n"
            "\n"
            "# Database\n"
            "DB_CONNECTION=mysql\n"
            "DB_DATABASE=old_db\n"
        )
        changes = {"APP_NAME": "NewName", "DB_DATABASE": "new_db", "DB_USERNAME": "root"}
        updated = envfile.apply(original, changes)
        
        self.assertIn("# Main Settings", updated)
        self.assertIn("APP_NAME=NewName", updated)
        self.assertIn("APP_ENV=local", updated)
        self.assertIn("# Database", updated)
        self.assertIn("DB_DATABASE=new_db", updated)
        self.assertIn("DB_USERNAME=root", updated)
        
        parsed = envfile.to_dict(updated)
        self.assertEqual(parsed["APP_NAME"], "NewName")
        self.assertEqual(parsed["DB_DATABASE"], "new_db")
        self.assertEqual(parsed["DB_USERNAME"], "root")

    def test_apply_deletion(self):
        original = "FOO=bar\nBAZ=qux\n"
        updated = envfile.apply(original, {"FOO": None})
        self.assertNotIn("FOO", updated)
        self.assertIn("BAZ=qux", updated)

    def test_looks_secret(self):
        self.assertTrue(envfile.looks_secret("APP_KEY"))
        self.assertTrue(envfile.looks_secret("DB_PASSWORD"))
        self.assertTrue(envfile.looks_secret("GITHUB_TOKEN"))
        self.assertTrue(envfile.looks_secret("AWS_SECRET_ACCESS_KEY"))
        self.assertFalse(envfile.looks_secret("APP_NAME"))
        self.assertFalse(envfile.looks_secret("DB_PORT"))
        self.assertFalse(envfile.looks_secret("VITE_APP_NAME"))
        self.assertFalse(envfile.looks_secret("NEXT_PUBLIC_API_URL"))


if __name__ == "__main__":
    unittest.main()

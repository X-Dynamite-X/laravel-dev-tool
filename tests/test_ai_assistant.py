import unittest
import tempfile
import shutil
import os
from ui.ai_assistant import generate_diff, apply_file_changes, revert_file_changes


class TestAiAssistant(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.sample_file = os.path.join(self.test_dir, "test.php")
        with open(self.sample_file, "w") as f:
            f.write("<?php\n\nfunction hello() {\n    return 'world';\n}\n")

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_generate_diff(self):
        orig = "line 1\nline 2\n"
        new = "line 1\nline 2 modified\nline 3\n"
        diff = generate_diff(orig, new, "test.txt")
        self.assertIn("-line 2", diff)
        self.assertIn("+line 2 modified", diff)
        self.assertIn("+line 3", diff)

    def test_apply_and_revert_changes(self):
        orig_content = "<?php\n\nfunction hello() {\n    return 'world';\n}\n"
        new_content = "<?php\n\nfunction hello() {\n    return 'universe';\n}\n"

        # Apply changes
        res = apply_file_changes(self.sample_file, new_content, create_backup=True)
        self.assertTrue(res["success"])
        self.assertTrue(os.path.isfile(res["backup"]))

        with open(self.sample_file) as f:
            self.assertEqual(f.read(), new_content)

        # Revert changes
        rev = revert_file_changes(self.sample_file)
        self.assertTrue(rev["success"])
        with open(self.sample_file) as f:
            self.assertEqual(f.read(), orig_content)
        self.assertFalse(os.path.isfile(res["backup"]))


if __name__ == "__main__":
    unittest.main()

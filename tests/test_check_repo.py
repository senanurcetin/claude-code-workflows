"""Run scripts/check_repo.py on a small temporary repository. Standard library only."""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "check_repo.py"


def check(markdown):
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "scripts").mkdir()
        (root / "skills").mkdir()
        shutil.copy(SCRIPT, root / "scripts" / "check_repo.py")
        (root / "README.md").write_text(markdown, encoding="utf-8")
        return subprocess.run([sys.executable, str(root / "scripts" / "check_repo.py")],
                              capture_output=True, text=True)


class FenceTests(unittest.TestCase):
    def test_link_inside_fence_is_skipped(self):
        result = check("```\n[x](missing.md)\n```\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_closing_fence_with_trailing_spaces(self):
        result = check("```\n[x](missing-inside.md)\n```  \n[y](missing-outside.md)\n")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("missing-outside.md", result.stdout)
        self.assertNotIn("missing-inside.md", result.stdout)

    def test_closing_fence_with_trailing_tab(self):
        result = check("~~~~\n[x](missing-inside.md)\n~~~~\t\n[y](missing-outside.md)\n")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("missing-outside.md", result.stdout)

    def test_info_string_does_not_close(self):
        result = check("```\n```python\n[x](missing.md)\n```\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()

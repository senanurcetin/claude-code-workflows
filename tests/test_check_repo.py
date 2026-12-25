"""Run scripts/check_repo.py on a small temporary repository. Standard library only."""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_repo.py"

if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from scripts.check_repo import check


class CheckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.skill = self.root / "skills" / "demo" / "SKILL.md"
        self.skill.parent.mkdir(parents=True)
        self.skill.write_text("---\nname: demo\ndescription: A demo\n---\n", encoding="utf-8")
        self.readme = self.root / "README.md"

    def test_valid_skill(self):
        self.readme.write_text("[Demo](skills/demo/SKILL.md)", encoding="utf-8")
        self.assertEqual(check(self.root), [])

    def test_missing_frontmatter(self):
        self.skill.write_text("# Demo", encoding="utf-8")
        self.assertEqual(check(self.root), ["skills/demo/SKILL.md: missing YAML frontmatter"])

    def test_name_mismatch(self):
        self.skill.write_text("---\nname: other\ndescription: A demo\n---\n", encoding="utf-8")
        self.assertEqual(check(self.root), ["skills/demo/SKILL.md: name must equal folder name 'demo'"])

    def test_empty_description(self):
        self.skill.write_text('---\nname: demo\ndescription: ""\n---\n', encoding="utf-8")
        self.assertEqual(check(self.root), ["skills/demo/SKILL.md: description is empty"])

    def test_broken_relative_link(self):
        self.readme.write_text("[Missing](missing.md#title)", encoding="utf-8")
        self.assertEqual(check(self.root), ["README.md: broken link missing.md#title"])

    def test_external_link(self):
        self.readme.write_text("[Example](https://example.org/)", encoding="utf-8")
        self.assertEqual(check(self.root), [])

    def test_anchor(self):
        self.readme.write_text("[Demo](#demo)", encoding="utf-8")
        self.assertEqual(check(self.root), [])


def run_cli(markdown):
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
        result = run_cli("```\n[x](missing.md)\n```\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "OK\n")

    def test_closing_fence_with_trailing_spaces(self):
        result = run_cli("```\n[x](missing-inside.md)\n```  \n[y](missing-outside.md)\n")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "README.md: broken link missing-outside.md\n1 problem(s)\n")

    def test_closing_fence_with_trailing_tab(self):
        result = run_cli("~~~~\n[x](missing-inside.md)\n~~~~\t\n[y](missing-outside.md)\n")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("missing-outside.md", result.stdout)

    def test_info_string_does_not_close(self):
        result = run_cli("```\n```python\n[x](missing.md)\n```\n")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory


def test_frontmatter_uses_one_matching_pair_of_quotes():
    name = "upstream-pr-evidence"
    cases = {
        "double-quoted name": (f'"{name}"', '"Evidence: upstream checks"'),
        "single-quoted name": (f"'{name}'", "'Evidence: upstream checks'"),
        "empty double-quoted description": (name, '""'),
        "empty single-quoted description": (name, "''"),
        "mismatched name quotes": (f"\"{name}'", "Evidence"),
        "two pairs of name quotes": (f'""{name}""', "Evidence"),
    }
    source = Path(__file__).resolve().parents[1] / "scripts" / "check_repo.py"
    actual = {}
    with TemporaryDirectory() as directory:
        root = Path(directory)
        checker = root / "scripts" / source.name
        checker.parent.mkdir()
        checker.write_bytes(source.read_bytes())
        skill = root / "skills" / name / "SKILL.md"
        skill.parent.mkdir(parents=True)
        for case, (skill_name, description) in cases.items():
            skill.write_text(
                f"---\nname: {skill_name}\ndescription: {description}\n---\n",
                encoding="utf-8",
            )
            output = StringIO()
            try:
                with redirect_stdout(output):
                    runpy.run_path(str(checker), run_name="__main__")
            except SystemExit as status:
                message = output.getvalue()
                absolute_prefix = f"{skill.resolve()}: "
                relative_prefix = f"{skill.relative_to(root).as_posix()}: "
                message = message.removeprefix(absolute_prefix).removeprefix(relative_prefix)
                actual[case] = (status.code, message)

    empty_description = (1, "description is empty\n1 problem(s)\n")
    invalid_name = (1, f"name must equal folder name '{name}'\n1 problem(s)\n")
    assert actual == {
        "double-quoted name": (0, "OK\n"),
        "single-quoted name": (0, "OK\n"),
        "empty double-quoted description": empty_description,
        "empty single-quoted description": empty_description,
        "mismatched name quotes": invalid_name,
        "two pairs of name quotes": invalid_name,
    }

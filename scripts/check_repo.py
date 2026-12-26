"""Validate skill frontmatter and relative Markdown links. Standard library only."""
import pathlib
import re
import sys


def frontmatter_value(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] in ('"', "'") and value[0] == value[-1]:
        return value[1:-1]
    return value


link = re.compile(r"\]\(([^)\s]+)\)")
fence_open = re.compile(r"(`{3,}|~{3,})")


def outside_fences(text):
    """The lines of a Markdown text that are not inside a fenced code block. A fence opens on a line starting
    with three or more backticks or tildes and closes on a line of at least as many of the same, which may
    be followed by spaces or tabs."""
    fence = None
    for line in text.splitlines():
        stripped = line.strip()
        if fence is None:
            opened = fence_open.match(stripped)
            if opened:
                fence = opened.group(1)
            else:
                yield line
        elif stripped.startswith(fence[0] * len(fence)) and not stripped.strip(fence[0]):
            fence = None


def check(root: pathlib.Path) -> list[str]:
    errors = []
    # Claude Code loads only a file named exactly SKILL.md. Compare names with == rather than glob, which is
    # case-insensitive on Windows and macOS: skill.md or Skill.md must fail the same way on every OS.
    with_skill_md = set()
    for folder in sorted(p for p in (root / "skills").iterdir() if p.is_dir()):
        if any(f.name == "SKILL.md" and f.is_file() for f in folder.iterdir()):
            with_skill_md.add(folder)
        else:
            errors.append(f"{folder.relative_to(root).as_posix()}: missing SKILL.md")

    def rel(path):
        """A path relative to the repository root, with forward slashes on every OS."""
        return path.relative_to(root).as_posix()

    for skill in sorted(root.glob("skills/*/SKILL.md")):
        if skill.parent not in with_skill_md:
            continue
        text = skill.read_text(encoding="utf-8")
        match = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
        if not match:
            errors.append(f"{rel(skill)}: missing YAML frontmatter")
            continue
        fields = dict(
            line.split(":", 1) for line in match.group(1).splitlines() if ":" in line
        )
        fields = {k.strip(): frontmatter_value(v) for k, v in fields.items()}
        if fields.get("name") != skill.parent.name:
            errors.append(f"{rel(skill)}: name must equal folder name '{skill.parent.name}'")
        if not fields.get("description"):
            errors.append(f"{rel(skill)}: description is empty")

    for md in sorted(root.rglob("*.md")):
        # templates/ holds fill-in placeholders such as [#N](link).
        if ".git" in md.parts or "templates" in md.parts:
            continue
        for target in (t for line in outside_fences(md.read_text(encoding="utf-8")) for t in link.findall(line)):
            if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0]
            if path and not (md.parent / path).exists():
                errors.append(f"{rel(md)}: broken link {target}")

    return errors


if __name__ == "__main__":
    errors = check(pathlib.Path(__file__).resolve().parent.parent)
    for err in errors:
        print(err)
    print("OK" if not errors else f"{len(errors)} problem(s)")
    sys.exit(1 if errors else 0)

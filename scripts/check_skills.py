"""Validate skill names, repository Markdown links, and evaluation files."""

import json
import re
import subprocess
from functools import cache
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
FRONT_MATTER = re.compile(r"\A---[ \t]*\n(.*?)^---[ \t]*(?:\n|\Z)", re.M | re.S)
SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MARKDOWN = MarkdownIt("commonmark").enable("table").enable("strikethrough")


def repository_files():
    output = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
    )
    paths = (Path(name) for name in output.decode("utf-8").split("\0") if name)
    return {
        path for path in paths
        if (ROOT / path).is_file() and (ROOT / path).resolve().is_relative_to(ROOT)
    }


def skill_error(path, files):
    if path not in files:
        return "missing SKILL.md"
    front_matter = FRONT_MATTER.match((ROOT / path).read_text(encoding="utf-8"))
    if not front_matter:
        return "missing YAML front matter"
    try:
        metadata = yaml.load(front_matter[1], Loader=yaml.BaseLoader)
    except yaml.YAMLError:
        return "invalid YAML front matter"
    name = metadata.get("name") if isinstance(metadata, dict) else None
    if not isinstance(name, str) or len(name) > 64 or not SKILL_NAME.fullmatch(name):
        return "name must be 1–64 lowercase letters, digits, or single hyphens between words"
    if name != path.parent.name:
        return f"name must match the directory name ({path.parent.name})"
    return None


def reject_json_constant(value):
    raise ValueError(f"{value} is not valid JSON")


def evaluation_errors(path):
    try:
        data = json.loads(
            (ROOT / path).read_text(encoding="utf-8"),
            parse_constant=reject_json_constant,
        )
    except ValueError as error:
        yield f"invalid JSON: {error}"
        return
    if not isinstance(data, dict) or not isinstance(data.get("evals"), list):
        yield "expected an object with an evals array"
        return
    if data.get("skill_name") != path.parent.parent.name:
        yield "skill_name must match the skill directory"

    used_ids = set()
    for position, case in enumerate(data["evals"], start=1):
        if not isinstance(case, dict):
            yield f"case {position} must be an object"
            continue
        case_id = case.get("id")
        if type(case_id) is not int or case_id in used_ids:
            yield f"case {position} must have a unique integer id"
        else:
            used_ids.add(case_id)
        for field in ("prompt", "expected_output"):
            value = case.get(field)
            if not isinstance(value, str) or not value.strip():
                yield f"case {position} needs a non-empty {field}"
        for field in ("files", "assertions"):
            values = case.get(field, [])
            if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
                yield f"case {position} {field} must be an array of strings"


@cache
def markdown_tokens(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    return MARKDOWN.parse(FRONT_MATTER.sub("", text, count=1))


@cache
def heading_ids(path):
    anchors = set()
    tokens = markdown_tokens(path)
    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        text = "".join(
            part.content for part in tokens[index + 1].children
            if part.type in {"text", "code_inline"}
        )
        base = re.sub(r"[^\w -]", "", text.lower()).replace(" ", "-")
        anchor = base
        suffix = 1
        while anchor in anchors:
            anchor = f"{base}-{suffix}"
            suffix += 1
        anchors.add(anchor)
    return anchors


def link_errors(path, targets):
    for token in markdown_tokens(path):
        for inline in token.children or []:
            if inline.type not in {"link_open", "image"}:
                continue
            destination = inline.attrGet("href" if inline.type == "link_open" else "src")
            try:
                url = urlsplit(destination)
            except ValueError:
                yield f"invalid Markdown link: {destination}"
                continue
            if url.scheme or url.netloc:
                continue
            relative = unquote(url.path)
            target = ROOT / path
            if relative:
                directory = ROOT if relative.startswith("/") else target.parent
                target = directory / relative.lstrip("/")
            target = target.resolve()
            if not target.is_relative_to(ROOT) or target.relative_to(ROOT) not in targets:
                yield f"broken repository link: {destination}"
            elif url.fragment and target.suffix.lower() == ".md":
                if unquote(url.fragment) not in heading_ids(target.relative_to(ROOT)):
                    yield f"missing Markdown heading: {destination}"


def main():
    files = repository_files()
    skills = sorted({
        Path(*path.parts[:2])
        for path in files
        if len(path.parts) > 2 and path.parts[0] == "skills"
    })
    targets = files | {parent for path in files for parent in path.parents}
    errors = []
    if not skills:
        errors.append("skills/: no skill directories found")
    for skill in skills:
        path = skill / "SKILL.md"
        error = skill_error(path, files)
        if error:
            errors.append(f"{path}: {error}")
        path = skill / "evals/evals.json"
        if path in files:
            errors.extend(f"{path}: {error}" for error in evaluation_errors(path))
    for path in sorted(files):
        if path.suffix.lower() == ".md":
            errors.extend(f"{path}: {error}" for error in link_errors(path, targets))
    if errors:
        print("\n".join(errors))
        return 1
    print(f"Validated {len(skills)} skills, repository Markdown links, and evaluation JSON.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

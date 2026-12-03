"""Validate every skill folder. Exit 1 on any problem.

Checks per skills/<name>/:
  - SKILL.md exists with YAML frontmatter: name (== folder name) and description (non-empty)
  - skill.yaml parses, is kind Skill, name matches folder, has a semver metadata.tag
  - SKILL.md stays under 500 lines (progressive disclosure)
Also checks every JSON schema in schemas/ is a valid JSON Schema.
"""
import json
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        err(f"{path}: missing YAML frontmatter")
        return {}
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        err(f"{path}: frontmatter is not valid YAML ({e})")
        return {}
    return data if isinstance(data, dict) else {}


skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
if not skills:
    err("no skills found under skills/")

for d in skills:
    md = d / "SKILL.md"
    if not md.exists():
        err(f"{d.name}: SKILL.md missing")
        continue
    fm = frontmatter(md)
    if fm.get("name") != d.name:
        err(f"{d.name}: frontmatter name {fm.get('name')!r} != folder name")
    if not str(fm.get("description", "")).strip():
        err(f"{d.name}: frontmatter description is empty")
    if len(md.read_text(encoding="utf-8").splitlines()) > 500:
        err(f"{d.name}: SKILL.md is over 500 lines")

    sy = d / "skill.yaml"
    if not sy.exists():
        err(f"{d.name}: skill.yaml missing")
        continue
    try:
        y = yaml.safe_load(sy.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        err(f"{d.name}: skill.yaml invalid YAML ({e})")
        continue
    meta = (y or {}).get("metadata", {})
    if (y or {}).get("kind") != "Skill":
        err(f"{d.name}: skill.yaml kind must be Skill")
    if meta.get("name") != d.name:
        err(f"{d.name}: skill.yaml metadata.name {meta.get('name')!r} != folder name")
    if not SEMVER.match(str(meta.get("tag", ""))):
        err(f"{d.name}: skill.yaml metadata.tag must be semver, got {meta.get('tag')!r}")

for sch in sorted((ROOT / "schemas").glob("*.json")):
    try:
        Draft202012Validator.check_schema(json.loads(sch.read_text(encoding="utf-8")))
    except Exception as e:  # noqa: BLE001
        err(f"{sch.name}: invalid JSON Schema ({e})")

if errors:
    print("VALIDATION FAILED")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"OK: {len(skills)} skills and schemas valid")

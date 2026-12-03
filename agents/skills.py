"""Load skills from agentregistry at a pinned version. Never from local skill folders.

Flow: registry/pins.json -> GET {registry}/v0/skills/{name}/{tag} -> must be Ready ->
fetch SKILL.md (and referenced files) from the registry-recorded repo URL at the pinned commit.
"""
import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from .llm import ROOT, env

CACHE = ROOT / ".cache" / "skills"


@dataclass
class Skill:
    name: str
    tag: str
    commit: str
    text: str
    references: dict = field(default_factory=dict)
    missing_refs: list = field(default_factory=list)

    def prompt(self) -> str:
        parts = [f"=== SKILL: {self.name}@{self.tag} ===\n{self.text}"]
        for fn, body in self.references.items():
            parts.append(f"=== REFERENCE ({fn}) ===\n{body}")
        return "\n\n".join(parts)

    def meta(self) -> dict:
        m = {"name": self.name, "tag": self.tag, "commit": self.commit}
        if self.missing_refs:
            m["missing_references"] = self.missing_refs
        return m


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "contract-risk-agent"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8")


def pins() -> dict:
    f = env().get("REGISTRY_PINS")  # e.g. registry/pins-1.0.0.json, to run an older version set
    path = (ROOT / f) if f and not Path(f).is_absolute() else Path(f) if f else ROOT / "registry" / "pins.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _load_local(name: str) -> Skill:
    """DEV ONLY (LOCAL_SKILLS=1): read the skill from skills/ to iterate fast. Flagged in the run log;
    official runs and scores must use the registry."""
    d = ROOT / "skills" / name
    text = (d / "SKILL.md").read_text(encoding="utf-8")
    refs = {r: (d / r).read_text(encoding="utf-8") for r in sorted(set(re.findall(r"references/[\w\-]+\.md", text)))
            if (d / r).exists()}
    return Skill(name, "LOCAL-DEV", "LOCAL-DEV", text, refs)


def load_skill(name: str) -> Skill:
    if env().get("LOCAL_SKILLS") == "1":
        return _load_local(name)
    tag = pins().get(name)
    if not tag:
        raise RuntimeError(f"skill {name!r} is not pinned in registry/pins.json")
    base = env().get("REGISTRY_URL", "http://localhost:12121")
    try:
        entry = json.loads(_get(f"{base}/v0/skills/{name}/{tag}"))
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"{name}@{tag} is not published in the registry at {base} ({e}). "
                           "No skill runs unless it is published.")
    ready = any(c.get("type") == "Ready" and c.get("status") == "True"
                for c in entry.get("status", {}).get("conditions", []))
    repo = entry["spec"].get("source", {}).get("repository")
    if not ready or not repo:
        raise RuntimeError(f"{name}@{tag} is registered but not Ready (source unresolved)")
    owner_repo = re.sub(r"^https://github\.com/|\.git$", "", repo["url"])
    commit, sub = repo["commit"], repo["subfolder"]
    print(f"  [registry] GET {base}/v0/skills/{name}/{tag} -> Ready, source {owner_repo}@{commit[:7]}:{sub}",
          flush=True)

    def fetch(rel: str) -> str:
        cached = CACHE / commit / sub / rel
        if cached.exists():
            return cached.read_text(encoding="utf-8")
        text = _get(f"https://raw.githubusercontent.com/{owner_repo}/{commit}/{sub}/{rel}")
        cached.parent.mkdir(parents=True, exist_ok=True)
        cached.write_text(text, encoding="utf-8", newline="\n")
        return text

    text = fetch("SKILL.md")
    refs, missing = {}, []
    for r in sorted(set(re.findall(r"references/[\w\-]+\.md", text))):
        try:
            refs[r] = fetch(r)
        except urllib.error.HTTPError:
            missing.append(r)  # reference mentioned but not in this skill's folder
    return Skill(name, tag, commit, text, refs, missing)

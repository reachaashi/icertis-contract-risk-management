"""List models available on your Groq account. Reads LLM_API_KEY from .env (never prints it)."""
import json, os, urllib.request
from pathlib import Path

env = {}
for line in (Path(__file__).resolve().parent.parent / ".env").read_text(encoding="utf-8").splitlines():
    if "=" in line and not line.lstrip().startswith("#"):
        k, v = line.split("=", 1); env[k.strip()] = v.strip()
key = env.get("LLM_API_KEY") or os.environ.get("LLM_API_KEY")
if not key:
    raise SystemExit("LLM_API_KEY is empty. Put your Groq key in .env first.")
req = urllib.request.Request(env.get("LLM_BASE_URL", "https://api.groq.com/openai/v1") + "/models",
                             headers={"Authorization": f"Bearer {key}", "User-Agent": "contract-risk-agent"})
for m in sorted(json.load(urllib.request.urlopen(req))["data"], key=lambda m: m["id"]):
    print(f"{m['id']:50} context={m.get('context_window')}")

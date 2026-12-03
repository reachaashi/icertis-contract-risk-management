"""Thin Groq (OpenAI-compatible) chat client with JSON mode and rate-limit retries."""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USAGE = {"calls": 0, "tokens": 0}


def env() -> dict:
    out = {}
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
    out.update({k: v for k, v in os.environ.items() if k.startswith(("LLM_", "REGISTRY_", "LOCAL_SKILLS"))})
    return out


def model_name() -> str:
    return env().get("LLM_MODEL", "")


def chat_json(system: str, user: str, max_tokens: int = 8000, fast: bool = False) -> dict:
    cfg = env()
    if not cfg.get("LLM_API_KEY"):
        raise SystemExit("LLM_API_KEY missing: set it in .env")
    body = {
        "model": (cfg.get("LLM_MODEL_FAST") or cfg["LLM_MODEL"]) if fast else cfg["LLM_MODEL"],
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_object"},
        "max_tokens": max_tokens,
        "temperature": 0,
        "reasoning_effort": cfg.get("LLM_REASONING_EFFORT_FAST", "low") if fast else cfg.get("LLM_REASONING_EFFORT", "medium"),
    }
    last_err = None
    for attempt in range(8):
        req = urllib.request.Request(
            cfg.get("LLM_BASE_URL", "https://api.groq.com/openai/v1") + "/chat/completions",
            json.dumps(body).encode(),
            {"Authorization": "Bearer " + cfg["LLM_API_KEY"], "Content-Type": "application/json",
             "User-Agent": "contract-risk-agent"},
        )
        try:
            r = json.load(urllib.request.urlopen(req, timeout=240))
            USAGE["calls"] += 1
            USAGE["tokens"] += r.get("usage", {}).get("total_tokens", 0)
            content = r["choices"][0]["message"].get("content") or ""
            return json.loads(content)
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:300]
            last_err = f"HTTP {e.code}: {detail}"
            if e.code == 400 and "reasoning_effort" in detail:
                body.pop("reasoning_effort", None)
                continue
            if e.code in (429, 500, 502, 503, 504):
                wait = min(float(e.headers.get("Retry-After") or 5 * (attempt + 1)), 60)
                time.sleep(wait)
                continue
            raise RuntimeError(last_err)
        except (json.JSONDecodeError, urllib.error.URLError, TimeoutError) as e:
            last_err = f"{type(e).__name__}: {e}"
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"LLM call failed after retries: {last_err}")

"""Run intake -> risk analyst for one contract; write outputs and a run log with pinned skill versions."""
import json
import time
from pathlib import Path

from . import intake_agent, risk_analyst_agent
from .llm import ROOT, USAGE, env, model_name


def run_contract(pdf: Path, our_side: str = "buyer", out_root: Path | None = None) -> dict:
    t0 = time.time()
    out = (out_root or ROOT / "outputs" / "latest") / pdf.stem
    out.mkdir(parents=True, exist_ok=True)
    intake = intake_agent.run(pdf, our_side)
    risk = risk_analyst_agent.run(intake)
    run_log = {
        "contract": pdf.name, "our_side": our_side, "model": model_name(),
        "dev_local_skills": env().get("LOCAL_SKILLS") == "1",
        "skills": intake["log"]["skills"] + risk["log"]["skills"],
        "rejected_clauses": intake["log"]["rejected_clauses"],
        "rejected_findings": risk["log"]["rejected_findings"],
        "llm_calls_total": USAGE["calls"], "tokens_total": USAGE["tokens"],
        "seconds": round(time.time() - t0, 1),
    }
    for name, obj in [("profile", intake["profile"]), ("clauses", intake["clauses"]),
                      ("assessment", risk["assessment"]), ("risk_register", risk["register"]),
                      ("run_log", run_log)]:
        (out / f"{name}.json").write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"register": risk["register"], "run_log": run_log, "dir": out}

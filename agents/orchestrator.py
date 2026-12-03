"""Orchestrator: runs every contract through intake -> risk analyst -> mitigation, pauses for a human to
approve each risk register, then hands approved registers to the reporter. No skills of its own."""
import json
import time
from collections import Counter
from pathlib import Path

from . import intake_agent, mitigation_agent, reporter_agent, risk_analyst_agent
from .llm import ROOT, USAGE, env, model_name

MAX_CONTRACTS = 10
MAX_REVISIONS = 2


def _write(d: Path, name: str, obj) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def register_markdown(reg: dict, plan: dict) -> str:
    mit = {m["finding_id"]: m for m in plan["mitigations"]}
    rows = ["| # | Band | Score | Category | Page | Quote | Why it is a risk | Action |", "|---|---|---|---|---|---|---|---|"]
    for i, f in enumerate(sorted(reg["findings"], key=lambda f: -f["score"]), 1):
        q = f["quote"].replace("|", "/")
        rows.append(f"| {i} | {f['band']} | {f['score']} | {f['category']} | {f['page']} | \"{q}\" | "
                    f"{f['why_risk'].replace('|', '/')} | {mit.get(f['id'], {}).get('action', '-')} |")
    return f"# Risk register: {reg['contract_id']} (our side: {reg['our_side']})\n\n" + "\n".join(rows) + "\n"


def review(reg: dict, plan: dict, auto: str | None) -> tuple[str, str]:
    """Human review gate. Returns ('approve'|'changes', feedback)."""
    if auto == "approve":
        return "approve", ""
    c = Counter(f["band"] for f in reg["findings"])
    print(f"\n=== REVIEW: {reg['contract_id']}  High={c['High']} Medium={c['Medium']} Low={c['Low']} ===")
    for f in sorted(reg["findings"], key=lambda f: -f["score"]):
        print(f"  [{f['band']:6} {f['score']:2}] p{f['page']} {f['category']}: {f['quote'][:90]}")
    while True:
        ans = input("Approve this register? [a]pprove / [c]hanges needed: ").strip().lower()
        if ans in ("a", "approve"):
            return "approve", ""
        if ans in ("c", "changes"):
            return "changes", input("What should the risk analyst change? ").strip()


def run(pdfs: list[Path], our_side: str = "buyer", auto: str | None = None, out: Path | None = None) -> dict:
    if not 1 <= len(pdfs) <= MAX_CONTRACTS:
        raise SystemExit(f"Give 1 to {MAX_CONTRACTS} contracts, got {len(pdfs)}")
    bad = [p.name for p in pdfs if p.suffix.lower() not in (".pdf", ".docx")]
    if bad:
        raise SystemExit(f"Unsupported file type (PDF or Word only): {bad}")
    out = out or ROOT / "outputs" / time.strftime("run_%Y%m%d_%H%M%S")
    t0 = time.time()
    run_log = {"pins_file": env().get("REGISTRY_PINS", "registry/pins.json"), "model": model_name(), "dev_local_skills": env().get("LOCAL_SKILLS") == "1", "our_side": our_side,
               "contracts": [], "skills_used": {}}
    approved, plans = [], {}

    for pdf in pdfs:
        d = out / pdf.stem
        print(f"\n>>> {pdf.name}: intake")
        intake = intake_agent.run(pdf, our_side)
        feedback = ""
        for attempt in range(MAX_REVISIONS + 1):
            print(f">>> {pdf.name}: risk analysis" + (f" (revision {attempt})" if attempt else ""))
            risk = risk_analyst_agent.run(intake, feedback)
            print(f">>> {pdf.name}: mitigation")
            mit = mitigation_agent.run(risk["register"])
            decision, feedback = review(risk["register"], mit["plan"], auto)
            run_log["contracts"].append({"contract": pdf.name, "attempt": attempt, "decision": decision,
                                         "feedback": feedback})
            if decision == "approve":
                break
        else:
            print(f"!! {pdf.name}: not approved after {MAX_REVISIONS} revisions; excluded from the deck")
            continue
        for ag in (intake["log"], risk["log"], mit["log"]):
            for s in ag["skills"]:
                run_log["skills_used"][s["name"]] = s
        _write(d, "profile.json", intake["profile"]); _write(d, "clauses.json", intake["clauses"])
        _write(d, "assessment.json", risk["assessment"]); _write(d, "risk_register.json", risk["register"]); _write(d, "mitigation_plan.json", mit["plan"])
        (d / "risk_register.md").write_text(register_markdown(risk["register"], mit["plan"]), encoding="utf-8")
        _write(d, "agent_logs.json", {"intake": intake["log"], "risk": risk["log"], "mitigation": mit["log"]})
        approved.append(risk["register"]); plans[pdf.stem] = mit["plan"]

    if approved:
        print("\n>>> reporter: portfolio rollup and deck")
        summary = reporter_agent.rollup(approved)
        actions = Counter(m["action"] for p in plans.values() for m in p["mitigations"])
        patterns, slides, skill_meta = reporter_agent.narrative(summary, dict(actions))
        for s in skill_meta:
            run_log["skills_used"][s["name"]] = s
        _write(out, "portfolio_summary.json", {**summary, "patterns": patterns.get("patterns", [])})
        reporter_agent.build_deck(slides, summary, out / "executive_deck.pptx")
    run_log.update({"approved_contracts": len(approved), "llm_calls": USAGE["calls"], "tokens": USAGE["tokens"],
                    "seconds": round(time.time() - t0, 1)})
    _write(out, "run_log.json", run_log)
    print(f"\nDone. Outputs in {out}")
    return {"out": out, "run_log": run_log}

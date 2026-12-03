"""Risk analyst agent: assess -> identify per category (quote-or-reject) -> score.
Skills: risk-assessment, risk-identification, risk-scoring."""
import json

from . import pdftext, scoring
from .common import ask, check
from .skills import load_skill

CATS = ["liability", "indemnity", "termination", "renewal", "payment", "intellectual_property",
        "data_privacy", "compliance_governing_law", "contractual_consistency"]


def run(intake: dict, feedback: str = "") -> dict:
    profile, clauses, pages = intake["profile"], intake["clauses"], intake["pages"]
    text = pdftext.tagged(pages)
    side = profile["our_side"]
    log = {"agent": "risk_analyst", "skills": [], "rejected_findings": []}

    s1 = load_skill("risk-assessment")
    log["skills"].append(s1.meta())
    assessment = ask(
        "risk analyst", s1,
        f"We represent the {side}. Produce the assessment: one row per category in {CATS} with status "
        "(meets|deviates|missing), summary (what the contract provides, with section numbers) and issues "
        "(a list of {clause_ref, note}, one entry per failed test; a category may have several). Run every "
        "specific test from the framework against the whole text. "
        "Output JSON: {\"rows\": [{\"category\", \"status\", \"summary\", \"issues\"}]}.\n\n"
        f"CLAUSES:\n{json.dumps(clauses['clauses'])}\n\nCONTRACT TEXT:\n{text}", max_tokens=12000)
    rows = {r.get("category"): r for r in assessment.get("rows", [])}

    s2 = load_skill("risk-identification")
    log["skills"].append(s2.meta())
    framework = "\n".join(f"--- {k} ---\n{v}" for k, v in s1.references.items())
    findings = []
    for cat in CATS:
        row = rows.get(cat, {})
        ident = ask(
            "risk analyst", s2,
            f"We represent the {side}. Focus ONLY on category: {cat}. Apply that category's tests from the framework "
            "and return every distinct problem as a finding. A clause that favours us is NOT a risk. "
            "evidence_type is clause or absence.\n"
            "Output JSON: {\"findings\": [{\"evidence_type\", \"quote\", \"page\", \"why_risk\"}]}\n\n"
            + (f"HUMAN REVIEWER FEEDBACK (address it): {feedback}\n\n" if feedback else "")
            + f"FRAMEWORK:\n{framework}\n\nASSESSMENT FOR THIS CATEGORY:\n{json.dumps(row)}\n\nCONTRACT TEXT:\n{text}",
            max_tokens=5000)
        for f in ident.get("findings", []):
            f["category"] = cat
            page = pdftext.locate(f.get("quote", ""), pages, f.get("page"))
            if page is None or not f.get("why_risk"):
                log["rejected_findings"].append({"reason": "no verbatim quote / no reason", **f})
                continue
            findings.append({**f, "page": page})
    for i, f in enumerate(findings, 1):
        f["id"] = f"{profile['contract_id']}-r{i}"

    s3 = load_skill("risk-scoring")
    log["skills"].append(s3.meta())
    scores_by_id = {}
    for start in range(0, len(findings), 12):  # batches keep each call small
        batch = findings[start:start + 12]
        brief = [{k: f[k] for k in ("id", "category", "quote", "why_risk")} for f in batch]
        scored = ask(
            "risk analyst", s3,
            "Judge likelihood (1-5) and impact (1-5) for each finding from our side's perspective. "
            "Do NOT compute the score. Output JSON: {\"scores\": [{\"id\", \"likelihood\", \"impact\", \"reason\"}]}\n\n"
            f"FINDINGS:\n{json.dumps(brief)}")
        scores_by_id.update({s["id"]: s for s in scored.get("scores", [])})
    out = []
    for f in findings:
        s = scores_by_id.get(f["id"])
        try:
            sc = scoring.score(int(s["likelihood"]), int(s["impact"]))
        except Exception:  # noqa: BLE001
            log["rejected_findings"].append({"reason": "unscorable", **f})
            continue
        out.append({**f, **sc, "score_reason": s.get("reason", "")})
    register = {"contract_id": profile["contract_id"], "our_side": side, "findings": out}
    errs = check(register, "risk-register")
    if errs:
        raise RuntimeError(f"register invalid: {errs}")
    return {"assessment": assessment, "register": register, "log": log}

"""Mitigation agent: one action per risk using the fallback playbook. Skill: risk-mitigation."""
import json

from .common import ask, check, schema
from .skills import load_skill

ACTIONS = {"redline", "fallback", "escalate", "accept"}


def run(register: dict) -> dict:
    side = register["our_side"]
    findings = register["findings"]
    log = {"agent": "mitigation", "skills": [], "problems": []}
    if not findings:
        return {"plan": {"contract_id": register["contract_id"], "mitigations": []}, "log": log}

    skill = load_skill("risk-mitigation")
    log["skills"].append(skill.meta())
    brief = [{k: f[k] for k in ("id", "category", "quote", "why_risk", "band", "score")} for f in findings]
    raw = ask(
        "mitigation", skill,
        f"We represent the {side}. Give exactly one mitigation per finding, using the playbook. "
        "action is one of redline|fallback|escalate|accept. High-band findings must not be accepted. "
        "accept needs accept_reason. suggested_wording must be concrete contract language (or, for escalate, "
        "the question to put to legal or finance).\n"
        "Output JSON: {\"mitigations\": [{\"finding_id\", \"action\", \"owner_role\", \"suggested_wording\", "
        "\"accept_reason\"}]}\n\n"
        f"FINDINGS:\n{json.dumps(brief)}", max_tokens=12000)

    band = {f["id"]: f["band"] for f in findings}
    seen, out = set(), []
    for m in raw.get("mitigations", []):
        fid = m.get("finding_id")
        if fid not in band or fid in seen:
            log["problems"].append({"issue": "unknown or duplicate finding_id", **m})
            continue
        if m.get("action") not in ACTIONS or not m.get("suggested_wording") or not m.get("owner_role"):
            log["problems"].append({"issue": "incomplete mitigation", **m})
            continue
        if m["action"] == "accept" and (band[fid] == "High" or not m.get("accept_reason")):
            log["problems"].append({"issue": "High risks cannot be accepted / accept needs a reason; escalated",
                                    **m})
            m = {**m, "action": "escalate"}
        seen.add(fid)
        out.append(m)
    for fid in band:
        if fid not in seen:
            log["problems"].append({"issue": "no mitigation returned; defaulted to escalate", "finding_id": fid})
            out.append({"finding_id": fid, "action": "escalate", "owner_role": "legal",
                        "suggested_wording": "Escalate to legal for a recommended position.", "accept_reason": None})
    plan = {"contract_id": register["contract_id"], "mitigations": out}
    errs = check(plan, "mitigation-plan")
    if errs:
        raise RuntimeError(f"mitigation plan invalid: {errs}")
    return {"plan": plan, "log": log}

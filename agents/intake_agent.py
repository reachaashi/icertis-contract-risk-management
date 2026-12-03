"""Intake agent: contract -> profile + verified clause list. Skills: contract-intake, clause-extraction."""
import json
from pathlib import Path

from . import pdftext
from .common import ask, check, schema
from .skills import load_skill


def run(pdf: Path, our_side: str = "buyer") -> dict:
    pages = pdftext.read_pages(pdf)
    text = pdftext.tagged(pages)
    cid = pdf.stem
    log = {"agent": "intake", "skills": [], "rejected_clauses": []}

    s1 = load_skill("contract-intake")
    log["skills"].append(s1.meta())
    profile = ask(
        "intake", s1,
        f"Build the contract profile.\ncontract_id: {cid}\nfile_name: {pdf.name}\nour_side: {our_side}\n"
        f"page_count: {len(pages)}\nOutput JSON matching this schema:\n{json.dumps(schema('contract-profile'))}"
        f"\n\nCONTRACT TEXT:\n{text}")
    profile.update({"contract_id": cid, "file_name": pdf.name, "our_side": our_side, "page_count": len(pages)})
    errs = check(profile, "contract-profile")
    if errs:
        raise RuntimeError(f"profile invalid: {errs}")

    s2 = load_skill("clause-extraction")
    log["skills"].append(s2.meta())
    raw = ask(
        "intake", s2,
        "Extract the key clauses. Classify each clause by what it SAYS, not by its heading: headings in these "
        "documents are sometimes wrong.\n"
        f"Output JSON matching this schema:\n{json.dumps(schema('clause-list'))}\n\nCONTRACT TEXT:\n{text}")
    clauses = []
    for c in raw.get("clauses", []):
        page = pdftext.locate(c.get("text", ""), pages, c.get("page"))
        if page is None:
            log["rejected_clauses"].append({"reason": "text not verbatim in contract", **c})
            continue
        clauses.append({**c, "page": page})
    clause_list = {"contract_id": cid, "clauses": clauses}
    errs = check(clause_list, "clause-list")
    if errs:
        raise RuntimeError(f"clause list invalid: {errs}")
    return {"profile": profile, "clauses": clause_list, "pages": pages, "log": log}

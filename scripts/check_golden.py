"""Check golden answers: every expected quote must appear verbatim on its page of the PDF.
Usage: python scripts/check_golden.py
"""
import json, re, sys
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
norm = lambda s: re.sub(r"\s+", " ", s.replace("\u200b", "")).strip()
bad = 0
for g in sorted((ROOT / "tests" / "golden").glob("*.json")):
    doc = json.loads(g.read_text(encoding="utf-8"))
    pdf = pymupdf.open(ROOT / doc["file"])
    pages = [norm(p.get_text()) for p in pdf]
    for f in doc["expected_findings"]:
        ok = norm(f["quote"]) in pages[f["page"] - 1]
        elsewhere = [i + 1 for i, t in enumerate(pages) if norm(f["quote"]) in t]
        print(f"{'OK ' if ok else 'BAD'} {f['id']:7} p{f['page']} {f['category']:25} {f['expected_band']:6}" + ("" if ok else f"  (found on pages {elsewhere})"))
        bad += not ok
sys.exit(1 if bad else 0)

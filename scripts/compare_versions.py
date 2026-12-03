"""Compare two run folders (for example skills 1.0.0 vs 1.1.0) side by side. No LLM calls.

    python scripts/compare_versions.py outputs/demo/v1.0.0 outputs/demo/v1.1.0
"""
import json
import sys
from collections import Counter
from pathlib import Path

CATS = ["liability", "indemnity", "termination", "renewal", "payment", "intellectual_property",
        "data_privacy", "compliance_governing_law", "contractual_consistency"]


def load(run: Path) -> dict:
    log = json.loads((run / "run_log.json").read_text(encoding="utf-8"))
    contracts = {}
    for d in sorted(p for p in run.iterdir() if p.is_dir()):
        reg, asm = d / "risk_register.json", d / "assessment.json"
        if reg.exists():
            contracts[d.name] = {
                "findings": json.loads(reg.read_text(encoding="utf-8"))["findings"],
                "status": {r.get("category"): r.get("status") for r in
                           json.loads(asm.read_text(encoding="utf-8")).get("rows", [])} if asm.exists() else {},
            }
    return {"log": log, "contracts": contracts}


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    a, b = load(Path(sys.argv[1])), load(Path(sys.argv[2]))
    sa, sb = a["log"]["skills_used"], b["log"]["skills_used"]
    print("\nSKILL VERSIONS USED (from each run_log.json)")
    print(f"  {'skill':22} {'run A':10} {'run B':10}")
    for name in sa:
        va, vb = sa[name]["tag"], sb.get(name, {}).get("tag", "-")
        print(f"  {name:22} {va:10} {vb:10}" + ("   <-- changed" if va != vb else ""))
    print(f"  commits: A {sorted({s['commit'][:7] for s in sa.values()})}  B {sorted({s['commit'][:7] for s in sb.values()})}")

    for cid in a["contracts"]:
        if cid not in b["contracts"]:
            continue
        ca, cb = a["contracts"][cid], b["contracts"][cid]
        print(f"\n=== {cid} ===")
        for label, c in (("A", ca), ("B", cb)):
            bands = Counter(f["band"] for f in c["findings"])
            print(f"  run {label}: {len(c['findings'])} findings  High={bands['High']} Medium={bands['Medium']} Low={bands['Low']}")
        print(f"\n  {'category':26} {'A: verdict':12} {'A: findings':12} {'B: verdict':12} B: findings")
        for cat in CATS:
            na = sum(f["category"] == cat for f in ca["findings"])
            nb = sum(f["category"] == cat for f in cb["findings"])
            print(f"  {cat:26} {ca['status'].get(cat, '(none)'):12} {na:<12} {cb['status'].get(cat, '(none)'):12} {nb}")
    print()


if __name__ == "__main__":
    main()

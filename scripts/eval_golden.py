"""Run the pipeline on golden contracts and report recall against the golden risks.

    python scripts/eval_golden.py                 # run all golden contracts (calls the LLM)
    python scripts/eval_golden.py --reuse         # score existing outputs/latest, no LLM calls
    python scripts/eval_golden.py 01_master-service
A golden risk is FOUND if a finding has the same category and its quote overlaps the golden quote.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agents import pipeline  # noqa: E402
from agents.pdftext import norm  # noqa: E402


def overlap(a: str, b: str) -> float:
    ta, tb = set(a.split()), set(b.split())
    return len(ta & tb) / max(1, min(len(ta), len(tb)))


def matches(gold: dict, f: dict) -> bool:
    if gold["category"] != f["category"]:
        return False
    ga, fa = norm(gold["quote"]).lower(), norm(f["quote"]).lower()
    return ga in fa or fa in ga or overlap(ga, fa) >= 0.5


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    reuse = "--reuse" in sys.argv
    golds = sorted((ROOT / "tests" / "golden").glob("*.json"))
    if args:
        golds = [g for g in golds if g.stem in args]
    tot_found = tot_gold = tot_find = 0
    for g in golds:
        gold = json.loads(g.read_text(encoding="utf-8"))
        outdir = ROOT / "outputs" / "latest" / g.stem
        if reuse:
            reg = json.loads((outdir / "risk_register.json").read_text(encoding="utf-8"))
        else:
            reg = pipeline.run_contract(ROOT / gold["file"], gold["our_side"])["register"]
        fs = reg["findings"]
        exp = gold["expected_findings"]
        used, found = set(), []
        for e in exp:  # one-to-one: a finding can satisfy only one golden risk
            hit = next((i for i, f in enumerate(fs) if i not in used and matches(e, f)), None)
            if hit is not None:
                used.add(hit)
                found.append(e)
        missed = [e for e in exp if e not in found]
        print(f"\n{g.stem}: recall {len(found)}/{len(exp)} = {100*len(found)//len(exp)}%  "
              f"(agent produced {len(fs)} findings)")
        for e in missed:
            print(f"   MISSED {e['id']} [{e['category']}, {e['expected_band']}] {e['quote'][:80]}")
        tot_found += len(found)
        tot_gold += len(exp)
        tot_find += len(fs)
    print(f"\nOVERALL recall {tot_found}/{tot_gold} = {100*tot_found//max(1,tot_gold)}%  "
          f"(target >= 80%)   findings produced: {tot_find}")


if __name__ == "__main__":
    main()

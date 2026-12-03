"""Score the agents against the mentor-provided golden answer (assessment style).

    python scripts/eval_mentor.py            # run the pipeline on the contract, then score (uses the registry)
    python scripts/eval_mentor.py --reuse    # score the existing outputs/latest/<contract> without re-running
    LOCAL_SKILLS=1 python scripts/eval_mentor.py   # DEV ONLY: skills from the local folder (not an official score)

Two scores:
  1. VERDICT   per golden item: does the agent's category status agree (meets vs. has-a-problem)?
  2. COVERAGE  per golden fact: is it surfaced by the agent's findings or assessment? (LLM judge, temperature 0)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agents import pipeline  # noqa: E402
from agents.llm import chat_json, env  # noqa: E402

GOLD = ROOT / "tests" / "golden" / "mentor" / "04_general-services.json"


def main() -> None:
    gold = json.loads(GOLD.read_text(encoding="utf-8"))
    cid = gold["contract_id"]
    outdir = ROOT / "outputs" / "latest" / cid
    if "--reuse" not in sys.argv:
        pipeline.run_contract(ROOT / gold["file"], "buyer")
    assessment = json.loads((outdir / "assessment.json").read_text(encoding="utf-8"))
    register = json.loads((outdir / "risk_register.json").read_text(encoding="utf-8"))
    run_log = json.loads((outdir / "run_log.json").read_text(encoding="utf-8"))

    status = {r.get("category"): r.get("status") for r in assessment.get("rows", [])}
    print(f"\nskills: {', '.join(s['name'] + '@' + s['tag'] for s in run_log['skills'])}"
          + ("   [DEV LOCAL SKILLS - not official]" if run_log.get("dev_local_skills") else ""))

    # 1) verdict agreement
    ok = 0
    print("\nVERDICT (expected vs agent)")
    for it in gold["items"]:
        got = status.get(it["category"], "(no row)")
        exp_meets = it["expected_status"] == "meets"
        agree = (got == "meets") == exp_meets and got != "(no row)"
        ok += agree
        print(f"  {'OK ' if agree else 'BAD'} #{it['n']:<2} {it['category']:26} expected={it['expected_status']:9} agent={got}")
    print(f"  verdict agreement: {ok}/{len(gold['items'])}")

    # 2) fact coverage via LLM judge
    facts = [{"id": f"{it['n']}.{i}", "category": it["category"], "fact": f}
             for it in gold["items"] for i, f in enumerate(it["risk_to_find"])]
    evidence = {
        "assessment": [{"category": r.get("category"), "status": r.get("status"), "issues": r.get("issues", r.get("note"))}
                       for r in assessment.get("rows", [])],
        "findings": [{"category": f["category"], "quote": f["quote"], "why_risk": f["why_risk"]}
                     for f in register["findings"]],
    }
    verdict = chat_json(
        "You are a strict grader. For each fact, decide if the EVIDENCE clearly surfaces it (same substance; "
        "wording may differ). If the fact says something is acceptable or 'NOT a risk', it is covered only if the "
        "evidence does not flag that as a problem. Output JSON: {\"coverage\": [{\"id\": \"...\", \"covered\": true|false}]}",
        f"FACTS:\n{json.dumps(facts)}\n\nEVIDENCE:\n{json.dumps(evidence)}", max_tokens=6000)
    cov = {c["id"]: bool(c.get("covered")) for c in verdict.get("coverage", [])}
    hit = sum(cov.get(f["id"], False) for f in facts)
    print("\nCOVERAGE (golden facts surfaced)")
    for it in gold["items"]:
        ids = [f"{it['n']}.{i}" for i in range(len(it["risk_to_find"]))]
        print(f"  #{it['n']:<2} {it['category']:26} {sum(cov.get(i, False) for i in ids)}/{len(ids)}")
    print(f"  fact coverage: {hit}/{len(facts)} = {100 * hit // len(facts)}%")
    print(f"\nFindings produced: {len(register['findings'])}   model: {env().get('LLM_MODEL')}")
    summary = {"verdict": f"{ok}/{len(gold['items'])}", "coverage": f"{hit}/{len(facts)}",
               "skills": {s["name"]: s["tag"] for s in run_log["skills"]}, "dev": run_log.get("dev_local_skills", False)}
    (ROOT / "outputs" / "latest" / "mentor_eval.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

"""Reporter agent: portfolio rollup + executive deck from APPROVED registers only.
Skills: portfolio-rollup, presentation. Numbers are computed in code; the model writes the narrative."""
import json
from collections import Counter
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from .common import ask
from .skills import load_skill

NAVY, GREY = RGBColor(0x1F, 0x2A, 0x44), RGBColor(0x55, 0x5B, 0x66)
BAND_COLOR = {"High": RGBColor(0xC0, 0x39, 0x2B), "Medium": RGBColor(0xE0, 0x8E, 0x0B),
              "Low": RGBColor(0x2E, 0x8B, 0x57)}


def rollup(registers: list[dict]) -> dict:
    allf = [dict(f, contract_id=r["contract_id"]) for r in registers for f in r["findings"]]
    per_contract = []
    for r in registers:
        c = Counter(f["band"] for f in r["findings"])
        per_contract.append({"contract_id": r["contract_id"], "high": c["High"], "medium": c["Medium"],
                             "low": c["Low"], "total_score": sum(f["score"] for f in r["findings"])})
    per_contract.sort(key=lambda x: (-x["high"], -x["total_score"]))
    by_cat = Counter(f["category"] for f in allf)
    cats_by_contract = {c: len({f["contract_id"] for f in allf if f["category"] == c}) for c in by_cat}
    return {
        "contracts": len(registers),
        "findings": len(allf),
        "by_band": dict(Counter(f["band"] for f in allf)),
        "by_category": dict(by_cat),
        "contracts_affected_by_category": cats_by_contract,
        "top_risks": sorted(allf, key=lambda f: -f["score"])[:10],
        "worst_contracts": per_contract,
    }


def narrative(summary: dict, mitigations: dict) -> tuple[dict, list, list]:
    s1, s2 = load_skill("portfolio-rollup"), load_skill("presentation")
    patterns = ask("reporter", s1,
        "Describe the 3 to 5 most important PATTERNS across contracts in one sentence each. Use only the numbers "
        "given. Output JSON: {\"patterns\": [\"...\"]}\n\n" + json.dumps(
            {k: summary[k] for k in ("contracts", "findings", "by_band", "by_category",
                                      "contracts_affected_by_category", "worst_contracts")}))
    slides = ask("reporter", s2,
        "Write 5 to 7 slides. Each slide: title and 3 to 5 short bullets (max 18 words each), only facts from the "
        "data given. Order: title and scope; portfolio at a glance; top risks; patterns; worst contracts; "
        "mitigation plan and owners; decisions needed. Do not invent numbers. "
        "Output JSON: {\"slides\": [{\"title\": \"...\", \"bullets\": [\"...\"]}]}\n\n" + json.dumps({
            "summary": {k: summary[k] for k in ("contracts", "findings", "by_band", "worst_contracts")},
            "top_risks": [{k: f[k] for k in ("contract_id", "category", "band", "why_risk")}
                          for f in summary["top_risks"][:6]],
            "patterns": patterns.get("patterns", []),
            "mitigation_actions": mitigations}))
    sl = slides.get("slides", [])
    if not 5 <= len(sl) <= 7:
        raise RuntimeError(f"deck must have 5 to 7 slides, model returned {len(sl)}")
    return patterns, sl, [s1.meta(), s2.meta()]


def build_deck(slides: list[dict], summary: dict, path: Path) -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]

    def text(slide, x, y, w, h, s, size, bold=False, color=NAVY):
        tf = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text, p.font.size, p.font.bold, p.font.color.rgb = s, Pt(size), bold, color
        return tf

    for i, sd in enumerate(slides, 1):
        s = prs.slides.add_slide(blank)
        bar = s.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(0.25))
        bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
        text(s, 0.7, 0.55, 12, 1.0, sd["title"], 34 if i > 1 else 40, True)
        tf = text(s, 0.7, 1.7, 7.6 if i == 2 else 12, 4.6, "", 20, color=GREY)
        for j, b in enumerate(sd["bullets"]):
            p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
            p.text, p.font.size, p.font.color.rgb = "•  " + b, Pt(20), GREY
            p.space_after = Pt(10)
        if i == 2:  # portfolio at a glance: band tiles
            for k, band in enumerate(["High", "Medium", "Low"]):
                n = summary["by_band"].get(band, 0)
                box = s.shapes.add_shape(1, Inches(8.8), Inches(1.7 + k * 1.5), Inches(3.8), Inches(1.3))
                box.fill.solid(); box.fill.fore_color.rgb = BAND_COLOR[band]; box.line.fill.background()
                tf2 = box.text_frame
                tf2.text = f"{n}  {band}"
                tf2.paragraphs[0].font.size, tf2.paragraphs[0].font.bold = Pt(32), True
                tf2.paragraphs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        text(s, 0.7, 6.95, 12, 0.4,
             f"Decision support, not legal advice.  Reviewed by a human before release.   {i}/{len(slides)}", 11)
    prs.save(path)

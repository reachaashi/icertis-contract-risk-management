"""Deterministic score and band. Must stay identical to skills/risk-scoring/scripts/score.py (tested)."""


def band(score: int) -> str:
    return "High" if score >= 15 else "Medium" if score >= 8 else "Low"


def score(likelihood: int, impact: int) -> dict:
    if not (1 <= likelihood <= 5 and 1 <= impact <= 5):
        raise ValueError("likelihood and impact must be 1..5")
    s = likelihood * impact
    return {"likelihood": likelihood, "impact": impact, "score": s, "band": band(s)}

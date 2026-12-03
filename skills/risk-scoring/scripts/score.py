"""Deterministic risk score and band. Usage: python score.py LIKELIHOOD IMPACT"""
import sys

def band(score: int) -> str:
    if score >= 15:
        return "High"
    if score >= 8:
        return "Medium"
    return "Low"

def score(likelihood: int, impact: int) -> dict:
    if not (1 <= likelihood <= 5 and 1 <= impact <= 5):
        raise ValueError("likelihood and impact must be 1..5")
    s = likelihood * impact
    return {"likelihood": likelihood, "impact": impact, "score": s, "band": band(s)}

if __name__ == "__main__":
    print(score(int(sys.argv[1]), int(sys.argv[2])))

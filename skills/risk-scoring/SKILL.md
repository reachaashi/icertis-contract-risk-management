---
name: risk-scoring
description: "Scores each risk finding on likelihood and impact (1 to 5 each) and bands it High, Medium or Low. Use after risk-identification to produce the scored risk register."
---

# Risk scoring

## When to use
After risk-identification.

## Steps
1. For each finding, judge likelihood (1-5) and impact (1-5) with a one-line reason.
2. Compute the score and band with `scripts/score.py` (do not do the arithmetic yourself).
   High 15-25, Medium 8-14, Low 1-7.

## Output
Scored risk register JSON matching `schemas/risk-register.schema.json`.

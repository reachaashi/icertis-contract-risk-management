---
name: portfolio-rollup
description: "Combines up to 10 contract risk registers into one portfolio view: top risks, repeating patterns and worst contracts. Use after the human reviewer approves the registers."
---

# Portfolio rollup

## When to use
After human approval, before building the deck. Input: approved registers (1 to 10).

## Steps
1. Count findings by band and by category across contracts.
2. List the top 10 risks by score.
3. Rank contracts by number of High risks, then total score.
4. Note patterns (for example the same category failing in 6 of 10 contracts).

## Output
Portfolio summary (JSON and a readable table).

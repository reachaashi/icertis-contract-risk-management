---
name: risk-identification
description: "Flags each gap or unfavorable term for one risk category, quoting the exact clause text and page. Use after risk-assessment, once per category. A finding without a verbatim quote is invalid."
---

# Risk identification

## When to use
After risk-assessment. Run once per category, so every category gets full attention.

## Rules (hard)
- Every finding has: category, **verbatim quote**, page, and why it is a risk.
- No quote, no finding. A quote is ONE contiguous passage copied exactly from the contract,
  at most 40 words. No ellipses, no "[...]", never join two separate passages, never paraphrase.
- Choose the quote that best shows the problem *for that category*. A payment risk must quote the
  payment wording, not the indemnity clause next to it.
- For a `missing` clause, set `evidence_type: "absence"` and quote the nearest anchor sentence
  (for example the scope, confidentiality or governing-law sentence) with its page.
- Use only the category ids from the risk framework.

## What to look for
Work through the category's specific tests in the framework. One finding per distinct issue; a category can
have several findings. Include gaps in a clause that exists (for example an indemnity with no defence or
settlement procedure, a liability cap with uncapped exceptions, interest or liquidated damages with no
calculation method, a breach-notice period with no security controls). Also flag internal contradictions
(two different notice periods or dates), one-sided terms against our side, placeholders and
inconsistent names or dates.

`why_risk` must state the concrete facts: the numbers, durations and section numbers involved, and both
values of any contradiction (for example "Section 3 gives 60 days, Section 21 gives 90 days").

Do not flag what is acceptable: if the assessment says the category `meets`, return no findings unless a
specific test clearly fails.

## Output
Findings for that category: `evidence_type`, `quote`, `page`, `why_risk`.

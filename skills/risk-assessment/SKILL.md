---
name: risk-assessment
description: "Applies the single risk framework to a contract: for each of the 9 categories, says what the contract provides, whether it meets what good looks like for our side, and lists every gap. Use before risk-identification to produce the per-contract assessment."
---

# Risk assessment

## When to use
After clause extraction. Produces the assessment that risk-identification works from.

## Steps
1. Read `references/framework.md`. It is the single source of truth for the 9 categories, "good", red flags and
   the specific tests per category.
2. For each category, run **every** specific test against the whole contract text, not only the extracted
   clauses (headings can be wrong; classify by what the text says).
3. Write a `summary`: one or two sentences saying what the contract actually provides for that category, with
   section numbers. Say plainly when something is acceptable.
4. Status: `meets` only if the category passes ALL tests; `deviates` if any test fails; `missing` if the
   contract has no provision at all. A clause that exists but has an exception, carve-out, contradiction or
   gap is `deviates`, never `meets` (for example a liability cap that does not apply to some obligations).
   Exception: `compliance_governing_law` is `meets` when governing law and venue are both stated; record any
   missing anti-bribery or regulatory wording in the summary as a gap instead of failing the category.
5. List every failed test as a separate issue with the clause reference and a one-line note. One category can
   have several issues.
6. Apply the perspective in the profile (`buyer` or `supplier`).

## Output
One row per category: `category`, `status`, `summary`, `issues` (list of `{clause_ref, note}`).

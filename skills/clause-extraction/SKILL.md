---
name: clause-extraction
description: "Finds and labels key clauses in a contract (liability, indemnity, termination, payment, IP, data privacy, renewal, governing law) with verbatim text and page numbers. Use after contract-intake."
---

# Clause extraction

## When to use
After contract-intake, before any risk analysis.

## Steps
1. Scan the page-tagged text for the 8 clause categories (ids in the risk framework).
2. For each clause found, copy the text **verbatim**. Never paraphrase inside `text`.
3. Record the page number and the section heading.
4. If a category has no clause, do not invent one; leave it out (risk-identification handles absences).

## Output
JSON matching `schemas/clause-list.schema.json`.

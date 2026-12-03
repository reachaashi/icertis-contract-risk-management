---
name: contract-intake
description: "Validates contract uploads (1 to 10 PDF or Word files) and builds a contract profile: parties, dates, term, value, contract type and which side we represent. Use at the start of every contract review, before any clause or risk work."
---

# Contract intake

## When to use
First step for every uploaded contract.

## Steps
1. Check the batch: 1 to 10 files, each `.pdf` or `.docx`. Reject anything else with a clear message
   (scanned images needing OCR are out of scope).
2. Extract text **per page** and keep page numbers (needed later for citations).
3. Identify: parties, effective date, term, total value, contract type
   (supplier, licensing, services, other).
4. Record `our_side` from the user's note (buyer or supplier). If absent, default to `buyer` and say so.

## Output
JSON matching `schemas/contract-profile.schema.json`. Use `null` for fields not found; never guess.

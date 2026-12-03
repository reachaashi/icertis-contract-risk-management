# Risk framework (single source of truth)

Every contract is checked against the same 8 categories and scored the same way,
so results are comparable across the set. Perspective = the side we represent
(buyer or supplier). If not given, assume **buyer**.

## Step 1: Categories (what we check)

| Category | What "good" looks like for us | Typical red flag |
|---|---|---|
| liability | Capped, mutual, excludes indirect losses | Unlimited liability on our side |
| indemnity | Mutual, limited to third-party claims | One-way indemnity in their favor |
| termination | Termination for convenience with notice | No exit except for breach |
| renewal | Notice before auto-renewal | Silent auto-renewal with price increase |
| payment | Clear terms, 45 to 60 days | Penalties or unclear price escalators |
| intellectual_property | We own what we pay for | Supplier keeps rights to deliverables |
| data_privacy | Data protection terms and breach notice | No data clauses for personal data |
| compliance_governing_law | Our preferred law and venue | Unfamiliar jurisdiction or missing anti-bribery terms |

Category ids above (snake_case) are the only allowed values in every JSON output.

## Step 2: Identification
Each finding records: contract, category, exact clause text quoted, page number, why it is a risk.
A finding without a verbatim quote and page is rejected.

## Step 3: Scoring
likelihood (1-5) x impact (1-5) = score 1-25.
- High: 15 to 25. Must be fixed before signature.
- Medium: 8 to 14. Negotiate if possible.
- Low: 1 to 7. Accept and monitor.

## Step 4: Mitigation
One action per risk, plus owner role and suggested wording:
redline | fallback | escalate | accept (accept needs a reason).

## Specific tests per category (apply every one; a category "meets" only if it passes ALL of them)

- **liability**: Is there a cap? Is it mutual? Are indirect losses excluded? Are there uncapped carve-outs
  against us? Does the text reference a liability clause that does not exist? Is the cap tied to the wrong
  party names or a placeholder?
- **indemnity**: Mutual? Limited to third-party claims? Does it cover IP infringement? Is it one-way against us?
- **termination**: Can we terminate for convenience? Is the notice period reasonable? Do two clauses give
  conflicting notice periods? Does only the other side have a convenience right? Is the cure period shorter
  than 30 days?
- **renewal**: Does it auto-renew? Is there a notice window and a price cap? Are start, end, effective or
  expiry dates missing, ambiguous (for example 06/03/2024) or contradictory?
- **payment**: Terms of 45 to 60 days? Late-payment interest or penalties? Can the other side set expenses or
  prices unilaterally? Is set-off waived? Do two clauses give different payment periods?
- **intellectual_property**: Who owns deliverables and custom work? Does the supplier keep rights to what we
  pay for? Is IP ownership silent for custom development?
- **data_privacy**: Are there personal-data terms (not just confidentiality)? Breach notification? A data
  processing agreement? Is personal data carved out of the protected information?
- **compliance_governing_law**: Is the governing law and venue stated and acceptable? Do jurisdictions in the
  contract disagree? Is there an anti-bribery or compliance clause?

A single category can have several issues. List each one separately.

## Category 9: contractual_consistency (added in 1.1.0)
Are the parties, signatories, execution and effective dates, and addresses identified consistently
throughout the document? Fail the test when: the named parties differ from the signature block; the
effective date is earlier or later than the execution date; a signing date is a placeholder or blank; an
address, name or role differs between sections; defined terms or party names are placeholders or belong to
another company.

## Additional tests added in 1.1.0 (apply to the matching category above)
- **liability**: Does the cap have exceptions (confidentiality, indemnity, other) that leave liability
  unlimited? Say which obligations escape the cap.
- **indemnity**: Beyond who indemnifies whom, is the procedure defined: claim notification, control of the
  defence, settlement approval, exceptions? A missing procedure is an issue.
- **payment**: Are liquidated damages, penalties or interest defined with a calculation method, and is it clear
  whether they are cumulative with other remedies? Unexplained amounts are an issue.
- **data_privacy**: Beyond a breach-notice period, are security controls, standards and incident response
  defined? A notice clause alone is "partial".
- **compliance_governing_law**: Governing law and venue present is good; still flag missing anti-bribery,
  anti-corruption or regulatory-compliance obligations.
- Distinguish a clause that is **acceptable** (say so: status `meets`) from one with a gap. Do not invent a
  problem where the contract is acceptable (for example an opt-in renewal with notice).

## Tuning notes (1.1.0)
- **contractual_consistency** tests, check each: named signatories vs named contacts; effective date vs
  execution date; blank or placeholder signing dates; addresses that differ between the header and the
  signature block; party names that differ between sections.
- **termination**: list every termination clause and its notice period and cure period side by side, then say
  whether they agree.
- **payment**: state the contract value, the payment term, any late interest rate, and any liquidated damages
  with whether a calculation method is given.
- **compliance_governing_law** is `meets` when law and venue are stated. Missing anti-bribery or regulatory
  clauses are reported as a gap in the summary.

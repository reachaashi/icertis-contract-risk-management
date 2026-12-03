# contract-risk-agent

An agentic workflow that reviews 1 to 10 contracts and produces, for each contract and for the whole set:
a risk assessment against a fixed framework, the specific risks (each quoting the clause and page),
a mitigation for every risk, and a short executive deck.

Everything runs from **versioned skills published in agentregistry**. No skill runs unless it is published
and Ready in the registry, and every run records exactly which skill versions it used.

> Decision support, **not legal advice**. A human approves every risk register before the deck is built.

## How it works

```
upload 1-10 contracts (PDF)
        |
  Orchestrator  ---- runs every step, tracks each contract, pauses for human review
        |
  Intake agent        contract-intake, clause-extraction
  Risk analyst agent  risk-assessment, risk-identification (per category), risk-scoring
  Mitigation agent    risk-mitigation (+ fallback playbook)
        |
  HUMAN REVIEW  -- approve, or send back to the risk analyst with feedback (max 2 revisions)
        |
  Reporter agent      portfolio-rollup, presentation  ->  executive_deck.pptx
```

Agents decide and coordinate; **skills hold the know-how** (each skill is a folder with a `SKILL.md`,
in the open Agent Skills format). Numbers (scores, bands, counts) are computed in code, not by the model.

### Guarantees enforced in code
- **No quote, no finding.** A finding whose quote is not a verbatim passage of the contract (checked against
  the PDF text) is rejected and logged.
- **Scores are deterministic:** likelihood x impact, High 15-25, Medium 8-14, Low 1-7.
- **High risks cannot be "accepted"** without escalation; every risk gets exactly one mitigation.
- **Only approved registers reach the deck.**

## Where agentregistry is used

| Step | What happens |
|---|---|
| Pin | `registry/pins.json` lists the version of each skill the agents must run |
| Lookup | Before any work, `agents/skills.py` calls `GET /v0/skills/<name>/<version>` on the registry |
| Gate | The skill must exist and be `Ready`, otherwise the run stops (no local fallback) |
| Source | The registry entry records the GitHub repo, **commit** and subfolder; `SKILL.md` is fetched from that commit |
| Audit | `outputs/<run>/run_log.json` records every skill name, version and commit used |

A version tag is only as repeatable as its commit pin: the registry let us re-apply an existing tag, so the
pinned `commit` is what actually guarantees the content. Treat a published tag as fixed and bump the number
for any change.

### Skill lifecycle
1. **Author** a skill in a branch. 2. **Check**: CI validates `SKILL.md`/`skill.yaml` and runs the Cisco Skill
Scanner (pinned 2.3.2). 3. **Test**: score against golden answers. 4. **Approve**: a reviewed pull request;
merging is the approval. 5. **Version**: semantic version in `skill.yaml` (`metadata.tag`) with the merge commit
as the source. 6. **Publish**: `arctl apply -f skills/<name>/skill.yaml`. 7. **Run**: agents use the pinned version.

## Risk framework
One source of truth: [`skills/risk-assessment/references/framework.md`](skills/risk-assessment/references/framework.md).
Nine categories (the original eight plus `contractual_consistency`, added in 1.1.0 from the mentor golden answer):
liability, indemnity, termination, renewal, payment, intellectual property, data privacy and security,
compliance and governing law, contractual consistency. Each has a "what good looks like" and specific tests.
Missing clauses are reported as `absence` findings that quote the nearest anchor sentence.

## Run it

Prerequisites: Docker Desktop, [`arctl`](https://github.com/agentregistry-dev/agentregistry/releases) v0.4.0,
Python 3.10+, a Groq API key.

```powershell
# 1. registry
$env:VERSION = "v0.4.0"
docker compose -f "$env:USERPROFILE\registry\agentregistry-compose.yml" up -d --wait   # compose file from the agentregistry repo (docker/docker-compose.yml)
foreach ($s in Get-ChildItem skills -Directory) { arctl apply -f "skills/$($s.Name)/skill.yaml" }

# 2. python
python -m pip install -r requirements.txt

# 3. config: copy .env.example to .env and fill in LLM_API_KEY and LLM_MODEL (never commit .env)

# 4. run one contract, or all sample contracts
python run.py tests\contracts\01_master-service.pdf --side buyer
python run.py --all
```

The run pauses for review: type `a` to approve or `c` to send it back with feedback.
Outputs go to `outputs/run_<timestamp>/`: per-contract risk register (JSON and Markdown), mitigation plan,
`portfolio_summary.json`, `executive_deck.pptx` and `run_log.json`.

Limits: 1 to 10 PDF contracts per run; scanned images (OCR) and MCP integrations are out of scope.

## Testing and results

- `python -m pytest tests` runs unit tests; `python scripts/check_golden.py` checks that every golden quote is
  verbatim in its contract. CI runs validate, scan and tests on every pull request.
- `python scripts/eval_mentor.py` scores contract 04 against the mentor-provided golden answer
  (verdict agreement per category and fact coverage, judged by an LLM at temperature 0).
- Draft golden answers (risk-quote style) exist for contracts 01, 02 and 04 in `tests/golden/`;
  contract 03 is held out.

| Skills | Verdict agreement | Golden facts surfaced | Note |
|---|---|---|---|
| 1.0.0 (before golden answer) | 6 / 10 | 5 / 26 (19%) | registry, official |
| improved, local dev run | 8 / 10 | 15 / 26 (57%) | dev score; official 1.1.0 score pending |

Only one mentor golden answer exists, so improvements were tuned on one contract; they are written as general
rules, and are checked on the other contracts and the held-out contract.

## Decisions
- **Plain Python + Groq (OpenAI-compatible API)** instead of Microsoft Agent Framework: fewer moving parts for a
  one-week build, easy to debug, and the skill loading is handled by our own registry loader.
- **Per-category risk identification:** one large prompt made the model stop early; focused calls per category
  raised recall.
- **Cheaper model for mechanical steps** (`LLM_MODEL_FAST`) to fit free-tier token limits.
- **Presentation:** a generic clean template (python-pptx); Icertis brand template out of scope for now.
- **Perspective:** default is `buyer`; pass `--side supplier` to flip it.

## Guardrails
No customer or confidential contracts (samples are public or synthetic), no secrets in the repo (`.env` is
git-ignored), the agent advises and a human approves, and every skill from outside the repo is scanned.

## Repository layout
`skills/` (8 skills) · `agents/` (5 agents + loader) · `registry/pins.json` · `schemas/` (JSON hand-offs) ·
`tests/contracts` and `tests/golden` · `scripts/` (validate, eval, golden check) · `outputs/` (run results) ·
`.github/workflows/ci.yml`

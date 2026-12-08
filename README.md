# TrustChain AI: a self-auditing decision engine

> AI decisions you can audit, from a system that audits itself.

TrustChain AI makes small-business loan decisions and, for every decision, produces a machine-readable **audit trail**: the evidence used, where each piece came from, what conflicts or gaps exist, how confident the system is, which policies applied, and what happened afterwards. When the real outcome arrives, it compares it with its prediction, works out **why** it was wrong, and updates how much it trusts each source next time.

**Live demo:** _add your Streamlit link here_  
**Demo video:** _add your recording link here_

---

## The problem

AI systems can output `Decision: APPROVE`, but it is hard to say how trustworthy that specific decision is. TrustChain AI closes that gap with an internal audit trail:

```
Evidence -> reasoning path -> uncertainty -> conflicting evidence
         -> policy constraints -> decision -> post-decision outcome
```

## What it does

| Requirement | How TrustChain AI handles it |
|---|---|
| Identify evidence used | Every input value is stored as an evidence item (field, value, source, timestamp) |
| Track source provenance | Each item records which source it came from (application form, bank statement, tax filing) |
| Evidence graph | A networkx graph links evidence, policies and the decision with `supports`, `contradicts` and `derived_from` edges |
| Detect conflicting evidence | The same field is compared across sources, and disagreements beyond a tolerance are flagged |
| Identify missing information | Required fields are checked against a schema |
| Estimate confidence | `model_prob x source_reliability x (1 - conflict_penalty) x (1 - missing_penalty)`, with a per-factor breakdown |
| Machine-readable decision trace | One JSON trace per decision, with a fixed schema |
| Tamper-evident audit log | Append-only ledger where each trace stores the hash of the previous one |
| Compare predicted vs actual outcome | Outcome simulator and feedback loop |
| Update future confidence | Each source has a Beta(alpha, beta) reliability that changes after wrong calls |
| Error attribution | Counterfactual analysis labels each miss: `bad_source`, `missing_info`, `ignored_conflict`, `model_error` or `policy_gap` |

## Architecture

```
 Input capture ---> Evidence store (with provenance)
                          |
                          v
                   Evidence graph
                          |
                          v
          Conflict detector + Missing-info detector
                          |
                          v
   Decision engine = policy rules (hard veto) + risk model
                          |
                          v
                  Confidence engine
                          |
                          v
        Decision: APPROVE / REJECT / ESCALATE  --> hash-chained trace ledger
                                                          |
                                                          v
                                   Outcome (repaid / defaulted)
                                                          |
                                                          v
                           Feedback: error attribution + reliability update
                                                          |
                                                          +--> next decision
```

Design choices:

- **Deterministic core.** Rules, a small logistic-regression model, graph checks and Beta-distribution reliability. There is no LLM in the decision path, so the audit trail is reproducible.
- **Reasoning path = steps actually executed** (rule fired, evidence contribution), not generated text.
- **Escalate instead of guess.** Low confidence or an unresolved conflict produces `ESCALATE` for a human.

## The demo story

Press **Run demo story** in the sidebar, or step through it manually:

1. **DEMO-A** has a hidden income conflict between sources. The system approves, with the conflict flagged and a reduced confidence.
2. The simulated outcome is **DEFAULT**.
3. Error attribution runs a counterfactual: it removes each piece of evidence and finds which one would have changed the decision. It labels the error and blames the source.
4. That source's reliability drops.
5. **DEMO-B**, a similar case, is now **ESCALATED** instead of approved.

On the **Audit Ledger** tab, press **Verify chain** (green), then **Tamper** and verify again (red).

## Screens

- **Decision Console:** decision badge, confidence and its breakdown, evidence table with provenance and reliability, conflicts and missing fields, reasoning steps, raw trace JSON, evidence graph (red edges = contradictions)
- **Audit Ledger:** hash-chained trace log, chain verification, tamper demo
- **Outcomes & Learning:** simulate an outcome, see the error attribution, and compare source reliability before and after

## Run it locally

Requires Python 3.11 or newer (tested on 3.12 and 3.14).

```bash
git clone https://github.com/ApoorvS004/Hackthon-Trustchain-AI
cd Hackthon-Trustchain-AI
python -m venv .venv
# Windows PowerShell:  .venv\Scripts\Activate.ps1
# Mac/Linux:           source .venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
```

Then open the address Streamlit prints (usually `http://localhost:8501`). If that port is blocked, add `--server.port 9123`.

Run the tests with `python -m pytest`.

## Project layout

```
app.py                 Streamlit UI (3 tabs + sidebar demo controls)
trustchain/            Core package: schemas, data generation, evidence graph,
                       checks, policy, model, reliability, confidence, engine,
                       ledger, feedback, demo story
scripts/demo.py        Command-line version of the demo story
tests/                 Tests (ledger tamper detection, reliability update, etc.)
requirements.txt       Dependencies
```

## Key assumptions

- Data is **synthetic** (200 seeded applicants plus two hand-crafted demo cases), generated so that conflicts and missing fields appear on purpose and outcomes are known.
- Every source starts at Beta(4, 1), a reliability of 0.8.
- A conflict counts as resolved only while every disputing source has reliability of at least 0.7. Values are then averaged, weighted by reliability.
- A hard-rule veto produces `REJECT`, even when there is also an unresolved conflict.
- Escalated cases are not scored against an outcome and do not change reliability. A wrong call changes reliability only when the attributed label is `bad_source`.

## Limitations and future work

- **Ledger deletions.** The hash chain detects edited records, but not records deleted from the end of the log. The fix is to anchor the latest hash externally (for example in object storage with retention or a ledger database) at regular intervals.
- **Synthetic data only.** Real deployment needs real documents, calibration on historical outcomes and fairness checks.
- **Optional LLM layer.** A model such as Amazon Bedrock could extract claims from unstructured documents and summarise traces, behind the deterministic engine.
- **Production storage.** Swap local files and SQLite for Postgres, an immutable object store and a query service.
- **Redress and reporting.** Dispute resolution and audit-report generation are natural next steps.

## Team

Built for a hackathon by Apoorv Shashwat.

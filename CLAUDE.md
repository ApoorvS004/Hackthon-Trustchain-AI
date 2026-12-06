Project: TrustChain AI, a self-auditing decision engine for small-business loan approval. Hackathon, I have ONE day. Python 3.11, networkx, scikit-learn, sqlite3, pytest. No LLM or cloud calls. Minimal code, no extra docs, no over-engineering. Put this spec in CLAUDE.md first.

Build package trustchain/ in one pass:
1. schemas.py: Evidence{id,field,value,source,timestamp}, Conflict, Decision, Trace (all JSON-serializable).
2. data_gen.py: 200 seeded applicants with fields income, credit_score, dti, years_in_business. Three sources: application_form, bank_statement, tax_filing. Plant income conflicts across sources in ~25% of cases, missing fields in ~15%, and a ground-truth default outcome where bank_statement is the most truthful source and application_form often overstates.
3. graph.py: networkx evidence graph. Nodes: evidence, policy, decision. Edges: supports, contradicts, derived_from.
4. checks.py: conflict detector (same field, differing values across sources beyond 10% tolerance) and missing-info detector (required fields schema).
5. policy.py: hard rules that can veto (dti>0.45 reject, credit_score<550 reject).
6. model.py: logistic regression risk score trained on the synthetic data.
7. reliability.py: per-source Beta(alpha,beta) in SQLite, mean = reliability, update(source, was_correct).
8. confidence.py: confidence = model_prob * avg_source_reliability * (1-conflict_penalty) * (1-missing_penalty). Return the per-factor breakdown.
9. engine.py: decide(case) -> APPROVE/REJECT/ESCALATE (escalate if confidence<0.6 or unresolved conflict). Reasoning path is a deterministic list of steps actually executed, never LLM text. Returns a Trace.
10. ledger.py: append-only JSONL, each trace stores prev_hash and its own sha256; verify_chain(); tamper(index) for demo.
11. feedback.py: record_outcome(trace_id, outcome); updates reliability of sources used; counterfactual error attribution (drop each evidence, re-run, see what flips); label bad_source | missing_info | ignored_conflict | model_error | policy_gap.
12. scripts/demo.py: story: conflicting case -> APPROVE with conflict flagged -> outcome DEFAULT -> attribution blames a source -> reliability drops -> similar case now ESCALATE. Print each step.

Add one pytest covering: ledger tamper detected, reliability drops after a wrong outcome.

UI (stage 2): app.py, Streamlit, dark theme, tabs Decision Console / Audit Ledger / Outcomes & Learning, plus a "Run demo story" sidebar button.

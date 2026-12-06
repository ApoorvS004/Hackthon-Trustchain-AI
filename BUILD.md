Create requirements.txt yourself as part of the build, then install it with .venv\Scripts\python.exe -m pip install -r requirements.txt. I'm on Windows, so use Windows-style commands.

Do this as ONE continuous build in two stages. 
Stage 1 = the backend (everything in the first spec). Stage 2 = the Streamlit UI (second spec).
Rules:
- After Stage 1 passes its tests and demo.py runs, run git add -A && git commit -m "backend done", then continue straight into Stage 2.
- After Stage 2 runs without import errors, commit again with "ui done".
- Don't stop to ask me questions; make reasonable assumptions and list them at the end.
- Don't re-read files you just wrote. Keep each tool output short.
- If you are running low on budget, commit what works, write TODO.md listing what's left, and stop.

------------------------------------------------------------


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

Add one pytest covering: ledger tamper detected, reliability drops after a wrong outcome. Run tests and demo.py, fix failures, then give a 6-line summary. Do NOT build UI yet.

------------------------------------------------------------


Read CLAUDE.md and the trustchain/ package signatures only (don't re-read everything). Build app.py, a Streamlit app with a dark clean theme and 3 tabs:
1. Decision Console: case selector; big decision badge (green APPROVE, red REJECT, amber ESCALATE); confidence meter with its factor breakdown; evidence table with source and reliability; conflicts and missing fields as warning cards; numbered reasoning steps; expander with the raw trace JSON; the evidence graph rendered via networkx+matplotlib (red edges = contradicts).
2. Audit Ledger: table of traces with hashes; "Verify chain" button (green/red result); "Tamper with record" button that corrupts one entry so verification visibly fails.
3. Outcomes & Learning: "Simulate outcome" button on a decided case; shows predicted vs actual, error attribution label with explanation, and a bar chart of source reliability before vs after.
Use st.session_state. Add a "Run demo story" sidebar button that does what scripts/demo.py does. Run it headless for import errors, fix them, then summarize in 4 lines.

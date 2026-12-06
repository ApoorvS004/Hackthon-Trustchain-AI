import json
import sqlite3
from contextlib import closing

from .engine import evaluate
from .ledger import digest
from .schemas import Evidence

EXPLANATIONS = {
    "bad_source": "Removing evidence from this source changes the decision: it drove the error.",
    "missing_info": "No single source drove the error and required fields were missing.",
    "ignored_conflict": "No single source drove the error, but sources disagreed and the engine went ahead.",
    "model_error": "Evidence was complete and consistent: the risk model got it wrong.",
    "policy_gap": "The case was close to a hard-rule limit that did not veto it.",
    "correct": "The decision matched the outcome.",
    "no_prediction": "The case was escalated, so the engine made no call to score.",
}


def attribute(engine, record):
    """Drop each evidence item, re-run, and report which removals change the decision."""
    evidence = [Evidence(**e) for e in record["evidence"]]
    original = record["decision"]["outcome"]
    flips = []
    for e in evidence:
        rest = [x for x in evidence if x.id != e.id]
        if not any(x.field == e.field for x in rest):
            continue  # that would just create a missing field
        new = evaluate(rest, record["reliability"], engine.model)[0].outcome
        if new != original:
            flips.append({"evidence_id": e.id, "source": e.source, "field": e.field, "new_decision": new})
    return flips


def _label(record, flips):
    if flips:
        return "bad_source"
    if record["missing"]:
        return "missing_info"
    if record["conflicts"]:
        return "ignored_conflict"
    values = {e["field"]: e["value"] for e in record["evidence"]}
    near_limit = values.get("dti", 0) > 0.40 or values.get("credit_score", 850) < 600
    if record["decision"]["outcome"] == "APPROVE" and near_limit:
        return "policy_gap"
    return "model_error"


def record_outcome(engine, trace_id, outcome):
    """outcome: 'DEFAULT' or 'REPAID'. Each trace can be scored once."""
    if outcome not in ("DEFAULT", "REPAID"):
        raise ValueError("outcome must be DEFAULT or REPAID")
    record = engine.ledger.get(trace_id)
    if record["hash"] != digest(record):
        raise ValueError(f"trace {trace_id} was tampered with; refusing to learn from it")

    decided = record["decision"]["outcome"]
    predicted = {"APPROVE": "REPAID", "REJECT": "DEFAULT"}.get(decided)
    used = sorted({e["source"] for e in record["evidence"]})
    before = engine.store.all()
    flips, blamed, updates = [], [], {}
    if predicted is None:
        label = "no_prediction"
    elif predicted == outcome:
        label = "correct"
        updates = {s: True for s in used}
    else:
        flips = attribute(engine, record)
        label = _label(record, flips)
        if label == "bad_source":
            blamed = sorted({f["source"] for f in flips})
            updates = {s: s not in blamed for s in used}

    result = {"trace_id": trace_id, "decision": decided, "predicted": predicted, "actual": outcome,
              "label": label, "explanation": EXPLANATIONS[label], "blamed_sources": blamed,
              "flips": flips, "before": before}
    with closing(sqlite3.connect(engine.store.path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS outcomes(trace_id TEXT PRIMARY KEY, result TEXT)")
        try:
            db.execute("INSERT INTO outcomes VALUES(?,?)", (trace_id, json.dumps(result)))
        except sqlite3.IntegrityError:
            raise ValueError(f"outcome already recorded for {trace_id}") from None
    for source, ok in updates.items():
        engine.store.update(source, ok)
    result["after"] = engine.store.all()
    return result

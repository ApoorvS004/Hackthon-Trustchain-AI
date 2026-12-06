import uuid
from datetime import datetime, timezone

from . import checks, confidence, graph, policy
from .schemas import FIELDS, Decision, Trace

THRESHOLD = 0.6
TRUST_FLOOR = 0.7  # a conflict auto-resolves only while every disputing source is this reliable


def evaluate(evidence, reliability, model):
    """Pure decision pipeline: same inputs, same decision and same steps."""
    steps = [f"Loaded {len(evidence)} evidence items from {len({e.source for e in evidence})} sources"]
    missing = checks.detect_missing(evidence)
    steps.append(f"Checked required fields: missing {', '.join(missing) if missing else 'none'}")
    conflicts = checks.detect_conflicts(evidence)
    steps.append(f"Checked cross-source consistency: {len(conflicts)} conflict(s)")
    for c in conflicts:
        c.resolved = all(reliability[s] >= TRUST_FLOOR for s in c.values)
        how = ("resolved, all disputing sources are trusted" if c.resolved
               else f"UNRESOLVED, a disputing source is below {TRUST_FLOOR}")
        steps.append(f"Conflict on {c.field} (spread {c.spread:.0%}): {how}")

    values = {}
    for f in FIELDS:
        items = [e for e in evidence if e.field == f]
        if items:
            weight = sum(reliability[e.source] for e in items)
            values[f] = sum(e.value * reliability[e.source] for e in items) / weight
    steps.append("Reliability-weighted values: " + ", ".join(f"{k}={v:,.3g}" if v < 1 else f"{k}={v:,.0f}"
                                                              for k, v in values.items()))
    vetoes = policy.check(values)
    steps.append("Applied hard rules: " + ("; ".join(vetoes) if vetoes else "passed"))
    p_repay = 1 - model.p_default(values)
    steps.append(f"Scored with logistic regression: P(repay) = {p_repay:.3f}")

    used = sorted({e.source for e in evidence})
    conf, breakdown = confidence.compute(max(p_repay, 1 - p_repay), [reliability[s] for s in used],
                                         len(conflicts), len(missing))
    steps.append(f"Computed confidence = {conf:.3f}")

    if vetoes:
        outcome, why = "REJECT", "hard rule veto"
    elif any(not c.resolved for c in conflicts):
        outcome, why = "ESCALATE", "unresolved conflict"
    elif conf < THRESHOLD:
        outcome, why = "ESCALATE", f"confidence {conf:.3f} < {THRESHOLD}"
    else:
        outcome = "APPROVE" if p_repay >= 0.5 else "REJECT"
        why = f"confidence {conf:.3f} >= {THRESHOLD}"
    steps.append(f"Decision: {outcome} ({why})")
    return Decision(outcome, p_repay, conf, breakdown, vetoes), conflicts, missing, steps


class Engine:
    def __init__(self, store, ledger, model):
        self.store, self.ledger, self.model = store, ledger, model

    def decide(self, case):
        reliability = self.store.all()
        decision, conflicts, missing, steps = evaluate(case["evidence"], reliability, self.model)
        trace = Trace(uuid.uuid4().hex[:10], case["case_id"], datetime.now(timezone.utc).isoformat(),
                      case["evidence"], reliability, conflicts, missing, steps, decision)
        return self.ledger.append(trace)

    @staticmethod
    def graph(trace):
        return graph.build_graph(trace.to_dict() if isinstance(trace, Trace) else trace)

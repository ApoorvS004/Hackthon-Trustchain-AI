from .schemas import FIELDS, Conflict

TOLERANCE = 0.10


def detect_conflicts(evidence):
    out = []
    for f in FIELDS:
        values = {e.source: e.value for e in evidence if e.field == f}
        if len(values) < 2:
            continue
        hi, lo = max(values.values()), min(values.values())
        spread = (hi - lo) / max(abs(hi), 1e-9)
        if spread > TOLERANCE:
            out.append(Conflict(f, values, round(spread, 3)))
    return out


def detect_missing(evidence, required=FIELDS):
    present = {e.field for e in evidence}
    return [f for f in required if f not in present]

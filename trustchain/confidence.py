CONFLICT_STEP, MISSING_STEP, CAP = 0.05, 0.25, 0.5


def compute(model_prob, source_reliabilities, n_conflicts, n_missing):
    """Return (confidence, per-factor breakdown)."""
    avg = sum(source_reliabilities) / len(source_reliabilities) if source_reliabilities else 0.0
    conflict_penalty = min(CAP, CONFLICT_STEP * n_conflicts)
    missing_penalty = min(CAP, MISSING_STEP * n_missing)
    conf = model_prob * avg * (1 - conflict_penalty) * (1 - missing_penalty)
    return conf, {"model_prob": model_prob, "avg_source_reliability": avg,
                  "conflict_penalty": conflict_penalty, "missing_penalty": missing_penalty}

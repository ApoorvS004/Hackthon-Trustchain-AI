RULES = [
    ("max_dti", "dti", lambda v: v > 0.45, "dti > 0.45"),
    ("min_credit_score", "credit_score", lambda v: v < 550, "credit_score < 550"),
]


def check(values):
    """Names and descriptions of the hard rules that veto these resolved values."""
    return [f"{name}: {text}" for name, field, broken, text in RULES
            if field in values and broken(values[field])]

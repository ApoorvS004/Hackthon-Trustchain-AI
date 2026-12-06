import math
import random

from .schemas import FIELDS, SOURCES, Evidence

TS = "2026-01-01T00:00:00"


def make_evidence(case_id, source_values):
    """source_values: {source: {field: value}}"""
    return [Evidence(f"{case_id}-{s}-{f}", f, v, s, TS)
            for s, vals in source_values.items() for f, v in vals.items()]


def _observe(rng, truth, source, overstate):
    noise = {"application_form": (0.0, 0.03), "bank_statement": (-0.01, 0.01), "tax_filing": (-0.03, 0.02)}[source]
    income = truth["income"] * (1 + rng.uniform(*noise))
    if source == "application_form":
        income *= overstate
    return {
        "income": round(income),
        "credit_score": round(truth["credit_score"] + (0 if source == "bank_statement" else rng.randint(-5, 5))),
        "dti": round(truth["dti"] * (1 + rng.uniform(-0.02, 0.02)), 3),
        "years_in_business": truth["years_in_business"],
    }


def generate(n=200, seed=42):
    rng = random.Random(seed)
    conflicted = set(rng.sample(range(n), n // 4))  # 25% income conflicts
    gappy = set(rng.sample(range(n), round(n * 0.15)))  # 15% missing a field
    cases = []
    for i in range(n):
        truth = {
            "income": round(rng.uniform(20000, 150000)),
            "credit_score": rng.randint(500, 820),
            "dti": round(rng.uniform(0.10, 0.55), 3),
            "years_in_business": rng.randint(1, 20),
        }
        risk = (-(truth["income"] - 55000) / 12000 - (truth["credit_score"] - 640) / 60
                + (truth["dti"] - 0.35) * 8 - (truth["years_in_business"] - 5) / 5)
        defaulted = rng.random() < 1 / (1 + math.exp(-1.5 * risk))
        overstate = rng.uniform(1.25, 1.8) if i in conflicted else 1.0
        obs = {s: _observe(rng, truth, s, overstate) for s in SOURCES}
        if i in gappy:
            gone = rng.choice(FIELDS)
            for vals in obs.values():
                del vals[gone]
        case_id = f"APP-{i:03d}"
        cases.append({"case_id": case_id, "evidence": make_evidence(case_id, obs),
                      "truth": truth, "defaulted": defaulted})
    return cases


def demo_cases():
    """Two look-alike applicants whose application form overstates income."""
    def case(case_id, claimed, bank, tax, score, dti, years):
        incomes = dict(zip(SOURCES, (claimed, bank, tax)))
        obs = {s: {"income": v, "credit_score": score, "dti": dti, "years_in_business": years}
               for s, v in incomes.items()}
        return {"case_id": case_id, "evidence": make_evidence(case_id, obs), "defaulted": True,
                "truth": {"income": bank, "credit_score": score, "dti": dti, "years_in_business": years}}

    return [case("DEMO-A", 115000, 31000, 30000, 700, 0.30, 7),
            case("DEMO-B", 112000, 32000, 31000, 702, 0.29, 7)]

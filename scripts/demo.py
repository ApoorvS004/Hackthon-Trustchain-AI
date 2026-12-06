import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from trustchain.story import make_engine, run_story  # noqa: E402


def show(title, trace):
    print(f"\n== {title}: {trace.case_id} ==")
    for c in trace.conflicts:
        print(f"  CONFLICT {c.field}: {c.values} ({'resolved' if c.resolved else 'unresolved'})")
    for i, step in enumerate(trace.steps, 1):
        print(f"  {i}. {step}")


def main():
    engine = make_engine(ROOT / "data" / "demo", fresh=True)
    first, result, second = run_story(engine)
    show("1. Conflicting case", first)
    print(f"\n== 2. Outcome arrives: {result['actual']} (predicted {result['predicted']}) ==")
    print(f"\n== 3. Attribution: {result['label']} ==\n  {result['explanation']}")
    for f in result["flips"]:
        print(f"  drop {f['source']}.{f['field']} -> {f['new_decision']}")
    print(f"  blamed: {', '.join(result['blamed_sources'])}")
    print("\n== 4. Source reliability ==")
    for s, v in result["before"].items():
        print(f"  {s}: {v:.3f} -> {result['after'][s]:.3f}")
    show("5. Similar case", second)
    print(f"\nLedger chain intact: {engine.ledger.verify_chain()[0]}")
    assert (first.decision.outcome, second.decision.outcome) == ("APPROVE", "ESCALATE"), "story broke"


if __name__ == "__main__":
    main()

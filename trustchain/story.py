"""The demo story, shared by scripts/demo.py and the UI."""
from pathlib import Path

from .data_gen import demo_cases
from .engine import Engine
from .feedback import record_outcome
from .ledger import Ledger
from .model import RiskModel
from .reliability import ReliabilityStore


def make_engine(data_dir, fresh=False, model=None):
    data_dir = Path(data_dir)
    if fresh:
        for name in ("reliability.db", "ledger.jsonl"):
            (data_dir / name).unlink(missing_ok=True)
    return Engine(ReliabilityStore(data_dir / "reliability.db"), Ledger(data_dir / "ledger.jsonl"),
                  model or RiskModel())


def run_story(engine):
    first_case, similar_case = demo_cases()
    first = engine.decide(first_case)
    result = record_outcome(engine, first.trace_id, "DEFAULT")
    second = engine.decide(similar_case)
    return first, result, second

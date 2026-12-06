from dataclasses import asdict, dataclass, field

FIELDS = ["income", "credit_score", "dti", "years_in_business"]
SOURCES = ["application_form", "bank_statement", "tax_filing"]


@dataclass
class Evidence:
    id: str
    field: str
    value: float
    source: str
    timestamp: str


@dataclass
class Conflict:
    field: str
    values: dict  # source -> value
    spread: float  # (max - min) / max
    resolved: bool = False


@dataclass
class Decision:
    outcome: str  # APPROVE | REJECT | ESCALATE
    p_repay: float
    confidence: float
    breakdown: dict
    vetoes: list = field(default_factory=list)


@dataclass
class Trace:
    trace_id: str
    case_id: str
    timestamp: str
    evidence: list
    reliability: dict  # per-source reliability at decision time
    conflicts: list
    missing: list
    steps: list
    decision: Decision
    prev_hash: str = ""
    hash: str = ""

    def to_dict(self):
        return asdict(self)

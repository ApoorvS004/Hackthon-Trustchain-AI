import hashlib
import json
from pathlib import Path

GENESIS = "0" * 64


def digest(record):
    body = {k: v for k, v in record.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def records(self):
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line]

    def append(self, trace):
        records = self.records()
        trace.prev_hash = records[-1]["hash"] if records else GENESIS
        trace.hash = digest(trace.to_dict())
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(trace.to_dict()) + "\n")
        return trace

    def get(self, trace_id):
        for r in self.records():
            if r["trace_id"] == trace_id:
                return r
        raise KeyError(trace_id)

    def verify_chain(self):
        """(True, None) if intact, else (False, index of the first bad record)."""
        prev = GENESIS
        for i, r in enumerate(self.records()):
            if r["prev_hash"] != prev or r["hash"] != digest(r):
                return False, i
            prev = r["hash"]
        return True, None

    def tamper(self, index):
        """Demo only: flip a stored decision without re-hashing."""
        records = self.records()
        d = records[index]["decision"]
        d["outcome"] = "REJECT" if d["outcome"] == "APPROVE" else "APPROVE"
        self.path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")

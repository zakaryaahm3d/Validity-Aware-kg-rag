"""Data model and status ledger. Change status rules only with the owner's approval."""
from dataclasses import dataclass, field
from datetime import date

RELATIONS = {"supports", "refutes", "extends", "supersedes"}  # retraction is a ledger event
# Higher number wins when several events are active.
SEVERITY = {"valid": 0, "corrected": 1, "at_risk": 2, "contested": 3,
            "concern": 4, "superseded": 5, "retracted": 6}
USABLE = {"valid", "corrected"}
WARN = {"contested", "concern", "at_risk"}


@dataclass
class Claim:
    id: str
    paper_id: str
    text: str
    source_sentence: str
    published: date


@dataclass
class Event:                 # append-only ledger row
    claim_id: str
    status: str              # key of SEVERITY, or "reinstated"
    valid_from: date         # when it became true in the literature
    recorded_at: date        # when this system learned it
    cause: str               # notice id, claim id or propagation path


@dataclass
class Graph:
    claims: dict = field(default_factory=dict)
    edges: list = field(default_factory=list)      # (src, relation, dst): src relates to dst
    citations: list = field(default_factory=list)  # (citing_claim, cited_claim, label, weight)
    ledger: list = field(default_factory=list)

    def add_claim(self, c):
        self.claims[c.id] = c

    def add_edge(self, src, rel, dst):
        assert rel in RELATIONS and src in self.claims and dst in self.claims
        self.edges.append((src, rel, dst))

    def record(self, claim_id, status, valid_from, cause, recorded_at=None):
        assert status in SEVERITY or status == "reinstated"
        self.ledger.append(Event(claim_id, status, valid_from, recorded_at or valid_from, cause))

    def _ledger_states(self, claim_id, as_of, known_at):
        active = []
        rows = [e for e in self.ledger if e.claim_id == claim_id
                and e.valid_from <= as_of and e.recorded_at <= known_at]
        for e in sorted(rows, key=lambda e: (e.valid_from, e.recorded_at)):
            if e.status == "reinstated":
                active = [s for s in active if s != "retracted"]
            else:
                active.append(e.status)
        return active

    def status(self, claim_id, as_of, known_at=None):
        """Status on date as_of, using only what was recorded by known_at."""
        known_at = known_at or as_of
        active = self._ledger_states(claim_id, as_of, known_at)
        for src, rel, dst in self.edges:
            if dst != claim_id or self.claims[src].published > as_of:
                continue
            # A retracted claim can no longer refute or supersede anything.
            if "retracted" in self._ledger_states(src, as_of, known_at):
                continue
            if rel == "supersedes":
                active.append("superseded")
            elif rel == "refutes":
                active.append("contested")
        return max(active, key=SEVERITY.get, default="valid")

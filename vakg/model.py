"""Data model and status ledger. Change status rules only with the owner's approval."""
from dataclasses import dataclass, field
from datetime import date

RELATIONS = {"supports", "refutes", "extends", "supersedes"}  # retraction is a ledger event
# Higher number wins when several events are active.
# retracted_admin: retracted for non-finding reasons (duplicate publication, authorship...).
# The findings are not shown false, so the claim may be used only with a warning (I4).
SEVERITY = {"valid": 0, "corrected": 1, "at_risk": 2, "contested": 3, "retracted_admin": 4,
            "concern": 5, "superseded": 6, "retracted": 7}
USABLE = {"valid", "corrected"}
WARN = {"contested", "concern", "at_risk", "retracted_admin"}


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
    _in: dict = field(default_factory=dict, repr=False)       # dst claim -> edges into it
    _events: dict = field(default_factory=dict, repr=False)   # claim -> its ledger events

    def add_claim(self, c):
        self.claims[c.id] = c

    def add_edge(self, src, rel, dst):
        assert rel in RELATIONS and src in self.claims and dst in self.claims
        self.edges.append((src, rel, dst))
        self._in.setdefault(dst, []).append((src, rel, dst))

    def record(self, claim_id, status, valid_from, cause, recorded_at=None):
        assert status in SEVERITY or status == "reinstated"
        ev = Event(claim_id, status, valid_from, recorded_at or valid_from, cause)
        self.ledger.append(ev)
        self._events.setdefault(claim_id, []).append(ev)

    def _ledger_states(self, claim_id, as_of, known_at):
        active = []
        rows = [e for e in self._events.get(claim_id, ())
                if e.valid_from <= as_of and e.recorded_at <= known_at]
        for e in sorted(rows, key=lambda e: (e.valid_from, e.recorded_at)):
            if e.status == "reinstated":
                active = [s for s in active if s not in ("retracted", "retracted_admin")]
            else:
                active.append(e.status)
        return active

    def status(self, claim_id, as_of, known_at=None):
        """Status on date as_of, using only what was recorded by known_at."""
        known_at = known_at or as_of
        active = self._ledger_states(claim_id, as_of, known_at)
        for src, rel, dst in self._in.get(claim_id, ()):
            if self.claims[src].published > as_of:
                continue
            # A retracted claim can no longer refute or supersede anything.
            if "retracted" in self._ledger_states(src, as_of, known_at):
                continue
            if rel == "supersedes":
                active.append("superseded")
            elif rel == "refutes":
                active.append("contested")
        return max(active, key=SEVERITY.get, default="valid")

    def status_intervals(self, claim_id, as_of, known_at=None):
        """History as known at known_at: [(start, end or None, status)], ending at as_of (I3).

        Lets an answer say "valid from X until Y" instead of giving bare dates.
        """
        known_at = known_at or as_of
        c = self.claims[claim_id]
        days = {c.published}
        days |= {e.valid_from for e in self.ledger if e.claim_id == claim_id}
        days |= {self.claims[src].published for src, _, dst in self.edges if dst == claim_id}
        days = sorted(d for d in days if d <= as_of)
        out = []
        for d in days:
            st = self.status(claim_id, d, known_at)
            if out and out[-1][2] == st:
                continue
            if out:
                out[-1] = (out[-1][0], d, out[-1][2])
            out.append((d, None, st))
        return out

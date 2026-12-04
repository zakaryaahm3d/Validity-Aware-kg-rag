"""Invented three-claim example used by the demo and tests."""
from datetime import date

from .model import Claim, Graph


def toy_graph():
    g = Graph()
    d = date.fromisoformat
    for cid, text, pub in [
        ("A", "drug x reduces tumour growth in mice", "2019-01-01"),
        ("B", "drug x pathway enables combination therapy against tumour growth", "2020-01-01"),
        ("C", "drug x has no effect on tumour growth in a large replication", "2023-01-01"),
    ]:
        g.add_claim(Claim(cid, "paper-" + cid, text, text, d(pub)))
    g.add_edge("C", "refutes", "A")
    g.citations.append(("B", "A", "relies_on", 0.9))
    g.record("A", "retracted", d("2024-06-01"), "toy notice")
    return g

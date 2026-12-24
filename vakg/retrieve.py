"""P6: status-aware retrieval, answering, abstention."""
from .model import USABLE, WARN


def vector_search(graph, question, k=10):
    """TODO P6: replace word overlap with embeddings + FAISS."""
    q = set(question.lower().split())
    scored = [(len(q & set(c.text.lower().split())), c.id) for c in graph.claims.values()]
    return [cid for score, cid in sorted(scored, reverse=True)[:k] if score]


def expand(graph, ids, as_of):
    out = set(ids)
    for src, _, dst in graph.edges:
        if src in ids or dst in ids:
            out |= {src, dst}
    return sorted(c for c in out if graph.claims[c].published <= as_of)


def retrieve(graph, question, as_of, min_support=1):
    ids = expand(graph, vector_search(graph, question), as_of)
    status = {c: graph.status(c, as_of) for c in ids}
    support = [c for c in ids if status[c] in USABLE]
    return {
        "support": support,
        "warnings": [(c, status[c]) for c in ids if status[c] not in USABLE],
        "caution": [c for c in ids if status[c] in WARN],   # usable only with a warning
        "path": [e for e in graph.edges if e[0] in ids and e[2] in ids],
        "abstain": len(support) < min_support,  # TODO: tune on dev set only
    }


def generate_answer(question, evidence):
    raise NotImplementedError("TODO P6: prompt B4, then verify cited IDs are in the evidence")


def evidence_records(graph, claim_ids, as_of):
    """I3: evidence with explicit validity boundaries rather than bare dates."""
    out = []
    for cid in claim_ids:
        c = graph.claims[cid]
        iv = graph.status_intervals(cid, as_of)
        cur = iv[-1]
        valid_until = next((start for start, _, st in iv if st not in USABLE), None)
        why = [e.cause for e in graph.ledger if e.claim_id == cid and e.valid_from <= as_of]
        out.append({"id": cid, "text": c.text, "source_sentence": c.source_sentence,
                    "status": cur[2], "status_since": str(cur[0]),
                    "valid_from": str(c.published),
                    "valid_until": str(valid_until) if valid_until else None,
                    "why": why, "as_of": str(as_of)})
    return out

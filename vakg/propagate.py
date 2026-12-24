"""P5: invalidity propagation."""


def propagate(graph, as_of, threshold=0.5, max_hops=1):
    """Flag claims that rely on retracted or superseded ones. Only ever sets at_risk.
    Weight (0-1) comes from the citation-context label (prompt B3); decays per hop.
    Limitation: flags are not auto-withdrawn on reinstatement; rebuild the ledger then.
    """
    frontier = {c: 1.0 for c in graph.claims
                if graph.status(c, as_of) in {"retracted", "superseded"}}
    seen, flagged = set(frontier), {}
    for _ in range(max_hops):
        nxt = {}
        for citing, cited, label, weight in graph.citations:
            if cited in frontier and citing not in seen and label == "relies_on":
                score = frontier[cited] * weight
                if score >= threshold and graph.claims[citing].published <= as_of:
                    if score > nxt.get(citing, (0, ""))[0]:
                        nxt[citing] = (score, cited)
        for claim, (score, cause) in nxt.items():
            graph.record(claim, "at_risk", as_of, f"relies_on {cause} ({score:.2f})")
            flagged[claim] = score
        seen |= set(nxt)
        frontier = {c: s for c, (s, _) in nxt.items()}
    return flagged


def cite_link_flags(graph, as_of):
    """I5 baseline: flag every claim that cites a retracted or superseded claim, whatever the
    citation context says. Citation links alone are a weak signal, so this is what gated
    propagation must beat. Does not change the ledger."""
    bad = {c for c in graph.claims if graph.status(c, as_of) in {"retracted", "superseded"}}
    return {citing: 1.0 for citing, cited, _, _ in graph.citations
            if cited in bad and graph.claims[citing].published <= as_of}


def compare_flaggers(graph, as_of, gold_affected):
    """Precision and recall of link-only flagging versus dependence-gated propagation (H2, I5)."""
    import copy

    from .evaluate import precision_recall
    link = set(cite_link_flags(graph, as_of))
    gated = set(propagate(copy.deepcopy(graph), as_of))
    return {"citation_link": precision_recall(link, gold_affected),
            "gated": precision_recall(gated, gold_affected)}

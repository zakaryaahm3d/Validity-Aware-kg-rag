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

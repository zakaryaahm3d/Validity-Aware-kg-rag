"""P7: metrics and benchmark."""


# Each result: {"abstained": bool, "support": [ids], "warned": [ids]}
def stale_leakage(graph, results, as_of):
    """Share of ANSWERED questions relying on retracted or superseded claims without warning."""
    answered = [r for r in results if not r["abstained"]]
    bad = sum(any(graph.status(c, as_of) in {"retracted", "superseded"} and c not in r["warned"]
                  for c in r["support"]) for r in answered)
    return bad / len(answered) if answered else 0.0


def retraction_aware_score(graph, result, as_of):
    """R_a from the plan: 1 - uncontextualised retracted / max(1, supporting)."""
    bad = [c for c in result["support"]
           if graph.status(c, as_of) == "retracted" and c not in result["warned"]]
    return 1 - len(bad) / max(1, len(result["support"]))


def coverage(results):
    return sum(not r["abstained"] for r in results) / len(results) if results else 0.0


def precision_recall(predicted, gold):
    predicted, gold = set(predicted), set(gold)
    hit = len(predicted & gold)
    return (hit / len(predicted) if predicted else 0.0, hit / len(gold) if gold else 0.0)


def run_benchmark(systems, questions):
    raise NotImplementedError("TODO P7: baselines, ablations, bootstrap intervals")

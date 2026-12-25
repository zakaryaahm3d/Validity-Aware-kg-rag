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


def bootstrap_ci(values, n=2000, seed=1, alpha=0.05):
    """Mean and percentile bootstrap interval of a list of numbers (0/1 for rates)."""
    import random
    values = list(values)
    if not values:
        return {"mean": 0.0, "lo": 0.0, "hi": 0.0, "n": 0}
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(values, k=len(values))) / len(values) for _ in range(n))
    return {"mean": sum(values) / len(values), "lo": means[int(alpha / 2 * n)],
            "hi": means[int((1 - alpha / 2) * n) - 1], "n": len(values)}


def run_benchmark(systems, questions):
    """Apply each system (a function question -> result dict) to every question."""
    return {name: [system(q) for q in questions] for name, system in systems.items()}


# ---- I2: stale-document poisoning (idea from arXiv 2609.31342; verify before citing)
def poisoning_rate(items):
    """Share of questions answered correctly WITHOUT retrieval that become wrong once stale
    evidence is retrieved. items: [{"correct_without": bool, "correct_with": bool}]."""
    base = [i for i in items if i["correct_without"]]
    return sum(not i["correct_with"] for i in base) / len(base) if base else 0.0


def applicability_discrimination(valid_runs, stale_runs):
    """How much reliance on the same evidence drops when it is marked superseded or retracted.
    Each run is True if the answer followed the evidence. 1.0 = perfect, 0.0 = ignores status."""
    rate = lambda runs: sum(runs) / len(runs) if runs else 0.0
    return rate(valid_runs) - rate(stale_runs)


# ---- I6: as-of flip test
def flip_accuracy(pairs, same=lambda a, b: a.strip().lower() == b.strip().lower()):
    """pairs: [{"before": answer, "after": answer, "support_changed": bool}].
    The answer should change if and only if a supporting claim's status changed."""
    changed = [p for p in pairs if p["support_changed"]]
    stable = [p for p in pairs if not p["support_changed"]]
    flip_recall = sum(not same(p["before"], p["after"]) for p in changed) / len(changed) if changed else 0.0
    false_flip = sum(not same(p["before"], p["after"]) for p in stable) / len(stable) if stable else 0.0
    total = len(pairs)
    ok = sum((not same(p["before"], p["after"])) == p["support_changed"] for p in pairs)
    return {"accuracy": ok / total if total else 0.0, "flip_recall": flip_recall, "false_flip_rate": false_flip}

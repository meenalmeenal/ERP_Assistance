"""The five metrics, exactly as in validation/VALIDATION.md."""
def f1(pairs):
    tp = sum(g and p for g, p in pairs)
    wrong = sum(g != p for g, p in pairs)
    return 1.0 if tp + wrong == 0 else 2 * tp / (2 * tp + wrong)

def metrics(gold, preds):
    n = len(gold)
    cites = [any(c["id"] in g["relevant_source_ids"] for c in p["citations"])
             for g, p in zip(gold, preds) if g["relevant_source_ids"]]
    m = {
        "solvability_accuracy": sum(g["solvable_by_ai"] == p["solvable_by_ai"]["value"] for g, p in zip(gold, preds)) / n,
        "clarity_f1": f1([(not g["is_clear"], not p["clarity"]["is_clear"]) for g, p in zip(gold, preds)]),
        "technical_routing_f1": f1([(g["requires_technical_team"], p["requires_technical_team"]) for g, p in zip(gold, preds)]),
        "citation_hit_rate": sum(cites) / len(cites) if cites else 0,
        "avg_cost_usd_per_ticket": sum(p["telemetry"]["cost_usd"] for p in preds) / n,
    }
    return {k: round(v, 4) for k, v in m.items()}

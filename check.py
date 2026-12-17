import json, time
from solution import pipeline, retrieval

index = retrieval.Index()
for x in json.load(open("data/tickets/practice_tickets.json", encoding="utf-8")):
    time.sleep(20)
    p, g = pipeline.predict(x["input"], index), x["gold"]
    cites = [c["id"] for c in p["citations"]]
    bad = []
    if p["clarity"]["is_clear"] != g["is_clear"]: bad.append("clarity")
    if p["requires_technical_team"] != g["requires_technical_team"]: bad.append("routing")
    if g["relevant_source_ids"] and not set(cites) & set(g["relevant_source_ids"]): bad.append("citation")
    if bad: print(p["ticket_id"], bad, "got", cites, "expected", g["relevant_source_ids"])
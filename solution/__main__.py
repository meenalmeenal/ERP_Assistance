import argparse, json, os, sys
from pathlib import Path
from . import retrieval, pipeline, access, evaluate, config

def main():
    ap = argparse.ArgumentParser(prog="python -m solution")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("index").add_argument("--tickets", required=True)
    p = sub.add_parser("predict"); p.add_argument("--input", required=True); p.add_argument("--output", required=True)
    e = sub.add_parser("evaluate"); e.add_argument("--gold", required=True); e.add_argument("--out", required=True)
    v = sub.add_parser("view")
    v.add_argument("--predictions", required=True); v.add_argument("--ticket-id", required=True)
    v.add_argument("--role", required=True, choices=["client", "support", "functional", "developer"])
    v.add_argument("--user"); v.add_argument("--assigned-to")
    a = ap.parse_args()

    if a.cmd == "index":
        print(f"Indexed {retrieval.build_index(a.tickets)} documents")
    elif a.cmd == "view":
        for line in open(a.predictions, encoding="utf-8"):
            if line.strip() and (r := json.loads(line))["ticket_id"] == a.ticket_id:
                print(json.dumps(access.view(r, a.role, a.user, a.assigned_to), indent=2))
                return
        sys.exit("Ticket not found")
    else:
        if not config.API_KEY and "localhost" not in config.BASE_URL:
            sys.exit("Set LLM_API_KEY in .env")
        index = retrieval.Index()
        if a.cmd == "predict":
            with open(a.input, encoding="utf-8") as fin, open(a.output, "w", encoding="utf-8") as fout:
                for n, line in enumerate(filter(str.strip, fin), 1):
                    try:
                        ticket = json.loads(line)
                    except json.JSONDecodeError:
                        ticket = {"ticket_id": f"bad-line-{n}"}
                    fout.write(json.dumps(pipeline.predict(ticket, index)) + "\n")
                    fout.flush()
        else:
            items = json.loads(Path(a.gold).read_text(encoding="utf-8"))
            preds = [(__import__("time").sleep(20), pipeline.predict(x["input"], index))[1] for x in items]
            failed = sum(p["telemetry"]["input_tokens"] == 0 for p in preds)
            if failed:
                sys.exit(f"{failed} tickets failed (see warnings); metrics not written.")
            result = {"schema_version": "1.0", "candidate_name": os.getenv("CANDIDATE_NAME", "Meenal"),
                      "dataset": Path(a.gold).name, "n_tickets": len(items),
                      "metrics": evaluate.metrics([x["gold"] for x in items], preds)}
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
            lat = sorted(p["telemetry"]["latency_ms"] for p in preds)
            print(json.dumps(result["metrics"], indent=2), f"\np95 latency ms: {lat[int(.95 * (len(lat) - 1))]}")

main()

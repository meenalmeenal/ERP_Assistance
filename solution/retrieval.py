"""BM25 keyword search over past tickets and module notes (no dependencies)."""
import json, math, re
from collections import Counter
from . import config

STOP = set("a an the is are was to of in on for and or it this that we our i my be not no with at from has have can cannot".split())
CODE = re.compile(r"\b[A-Z]{2,4}-[A-Z]{2,5}-\d{3}\b")

def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]

def ticket_text(t):
    return " ".join(str(t.get(k) or "") for k in ("subject", "description", "attachments_text"))

def build_index(tickets_path):
    docs = []
    for t in json.loads(open(tickets_path, encoding="utf-8").read()):
        dev = t.get("resolved_by_role") == "developer"
        fix = " ".join([t.get("solution", "")] + t.get("resolution_steps", []))
        docs.append({
            "id": t["ticket_id"], "type": "ticket", "module": t.get("module"),
            "codes": sorted(set(t.get("error_codes", []) + CODE.findall(ticket_text(t)))),
            "developer": dev,
            "problem": ticket_text(t),
            # public/private split happens HERE, before any LLM sees the data
            "public": "" if dev else f"Cause: {t.get('root_cause','')} Fix: {fix}",
            "private": f"Cause: {t.get('root_cause','')} Fix: {fix}" if dev else "",
        })
    for m in config.MODULES:
        text = (config.ROOT / "data" / "modules" / f"{m}.txt").read_text(encoding="utf-8")
        risky = re.compile(r"developer|database|\bsql\b|patch|server|script|table|restart", re.I)
        lines = text.splitlines()
        docs.append({
            "id": f"MOD-{m.upper()}", "type": "module_note", "module": m,
            "codes": sorted(set(CODE.findall(text))), "developer": False, "problem": "",
            "public": "\n".join(l for l in lines if not risky.search(l)),
            "private": text,
        })
    config.INDEX.parent.mkdir(exist_ok=True)
    config.INDEX.write_text(json.dumps(docs, indent=1), encoding="utf-8")
    return len(docs)

class Index:
    def __init__(self):
        if not config.INDEX.exists():
            raise SystemExit("No index. Run: python -m solution index --tickets data/tickets/past_tickets.json")
        self.docs = json.loads(config.INDEX.read_text(encoding="utf-8"))
        self.tf = [Counter(tokens(f"{d['problem']} {d['public']} {d['private']}")) for d in self.docs]
        self.avg = sum(sum(c.values()) for c in self.tf) / len(self.tf)
        df = Counter(w for c in self.tf for w in c)
        n = len(self.docs)
        self.idf = {w: math.log(1 + (n - f + .5) / (f + .5)) for w, f in df.items()}

    def search(self, text, k=5):
        """Returns [(score 0..1, doc)]. An exact error-code match gets a boost."""
        q, codes = set(tokens(text)), set(CODE.findall(text.upper()))
        best = sum(self.idf.get(w, 0) for w in q) * 2.5 or 1
        out = []
        for d, c in zip(self.docs, self.tf):
            norm = 1.5 * (.25 + .75 * sum(c.values()) / self.avg)
            s = sum(self.idf[w] * c[w] * 2.5 / (c[w] + norm) for w in q if w in c) / best
            if codes & set(d["codes"]):
                s += .5
            out.append((min(s, 1.0), d))
        return sorted(out, key=lambda x: -x[0])[:k]

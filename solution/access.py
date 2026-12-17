"""Access control. Plain code, allow-list: the LLM and ticket text have no say."""
SHARED = ("ticket_id", "classification", "solution", "citations", "confidence")

def view(p, role, user=None, assigned_to=None):
    out = {k: p[k] for k in SHARED}
    if p["requires_technical_team"]:
        if role == "developer" and user and user == assigned_to:
            out["technical_solution"] = p["technical_solution"]
        elif role == "client":
            out["status"] = "Escalated to the technical team."
        else:
            out["status"] = "Technical ticket."
            out["short_summary"] = f"A {p['classification']['module']} issue that needs a developer."
    elif p["visibility"] == "manual":
        out["status"] = "Sent to a support person."
    return out

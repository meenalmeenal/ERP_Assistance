"""Demo web page: python -m solution.ui (local only)."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from . import pipeline, access, retrieval

PAGE = """<!doctype html><meta charset="utf-8"><title>Ticket Assistant</title>
<style>body{font-family:sans-serif;max-width:640px;margin:30px auto;padding:0 12px}
input,textarea,select,button{width:100%;box-sizing:border-box;margin:4px 0;padding:8px}
pre{white-space:pre-wrap;background:#f3f3f3;padding:12px}</style>
<h2>Ticket Assistant (demo)</h2>
<input id="subject" placeholder="Subject">
<textarea id="description" rows="4" placeholder="Description"></textarea>
<select id="role"><option>client</option><option>support</option><option>functional</option><option>developer</option></select>
<input id="user" placeholder="Your user ID (developer only)">
<input id="assigned" placeholder="Assigned developer ID">
<button onclick="go()">Analyse</button><pre id="out"></pre>
<script>
async function go(){
  const data = {};
  for (const k of ["subject","description","role","user","assigned"]) data[k] = document.getElementById(k).value;
  out.textContent = "Working...";
  try {
    const r = await fetch("/analyse", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(data)});
    out.textContent = JSON.stringify(await r.json(), null, 2);
  } catch (e) { out.textContent = "Request failed: " + e; }
}
</script>"""

index = retrieval.Index()

class Handler(BaseHTTPRequestHandler):
    def reply(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        self.reply(PAGE, "text/html")

    def do_POST(self):
        if self.headers.get("Content-Type") != "application/json":
            return self.send_error(415)
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        ticket = {"ticket_id": "T-99999", "subject": d["subject"], "description": d["description"]}
        result = pipeline.predict(ticket, index)
        # only the role-filtered view ever leaves the server
        self.reply(json.dumps(access.view(result, d["role"], d["user"], d["assigned"])), "application/json")

print("Open http://localhost:8000  (Ctrl+C to stop)")
HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
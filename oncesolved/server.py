"""Tiny stdlib web inbox: run tickets, approve/reject candidates, library."""
from __future__ import annotations
import html, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from .agent import OnceSolvedAgent
from .benchmark import seed_kb
from .dataset import all_tickets


def serve(backend, datapack_name, port):
    dp_id = backend.ensure_datapack(datapack_name)
    agent = OnceSolvedAgent(backend, dp_id)
    try:
        desc = backend.describe(dp_id)
        if not desc.get("knowledge_chunk_count"):
            seed_kb(agent)
    except Exception:
        seed_kb(agent)
    tickets = all_tickets()
    pending = {}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass
        def _send(self, body):
            data = body.encode()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
        def do_GET(self):
            rows = "".join(
                f'<li><b>{t["id"]}</b> [{t["kind"]}/{t["language"]}] true={t["root_cause"]} — {html.escape(t["text"][:140])} '
                f'<form method="post" action="/run" style="display:inline"><input type="hidden" name="id" value="{t["id"]}">'
                f'<button>Run</button></form></li>' for t in tickets)
            pend = "".join(f'<li>{html.escape(str(v))} <form method="post" action="/approve" style="display:inline">'
                           f'<input type="hidden" name="mid" value="{k}"><button>Approve & promote</button></form> '
                           f'<form method="post" action="/reject" style="display:inline"><input type="hidden" name="mid" value="{k}"><button>Reject</button></form></li>'
                           for k, v in pending.items()) or "<li>none</li>"
            lib = "".join(f'<li>{html.escape((r.get("data") or "")[:160])}</li>' for r in backend.list_promoted(dp_id, agent.service_conv)) or "<li>none promoted yet</li>"
            self._send(f"<h1>OnceSolved inbox</h1><p>Backend: <b>{backend.name}</b> · Datapack: {html.escape(datapack_name)} ({dp_id})</p>"
                       f"<h2>Memory library (human-approved)</h2><ul>{lib}</ul><h2>Pending candidates</h2><ul>{pend}</ul>"
                       f"<h2>Tickets</h2><ul>{rows}</ul>")
        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            form = parse_qs(self.rfile.read(n).decode())
            out = ""
            if self.path == "/run":
                tid = form.get("id", [""])[0]
                t = next(x for x in tickets if x["id"] == tid)
                # learning tickets draft a candidate; others solve
                try:
                    if t["kind"] == "learn":
                        cand = agent.draft_candidate(t); pending[cand["memory_id"]] = t["id"] + " " + cand["root_cause"]
                        out = f"candidate drafted {cand} — approve below"
                    else:
                        tr = agent.solve(t, use_memory=True)
                        out = json.dumps({k: tr[k] for k in ("ticket_id","triage_rc","decision","citation","wrong_reuse_avoided_rcs","prompt_tokens_estimate","elapsed_ms","answer")}, ensure_ascii=False)
                except Exception as e:
                    out = f"error: {e}"
            elif self.path == "/approve":
                mid = form.get("mid", [""])[0]; out = str(agent.approve(mid)); pending.pop(mid, None)
            elif self.path == "/reject":
                mid = form.get("mid", [""])[0]; out = str(agent.reject(mid)); pending.pop(mid, None)
            self._send(f'<pre>{html.escape(out)}</pre><p><a href="/">back</a></p>')

    print(f"OnceSolved inbox on http://127.0.0.1:{port} backend={backend.name} datapack={datapack_name}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()

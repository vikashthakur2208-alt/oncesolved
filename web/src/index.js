// OnceSolved live Worker — original build for ContextCon Challenge 2.
//
// Shape (inspired by the product pattern only; no competitor code/copy):
//   Cold ticket -> search confirmed memory BEFORE solving -> if no exact
//   signature fix, log a PRIVATE hypothesis and escalate -> a human clicks
//   Promote -> the same problem later reuses the confirmed fix in fewer
//   steps -> every trace is SHA-256 hashed and verifiable.
// Two governed stores: private hypotheses are never searchable as fixes;
// only human-promoted memories in the confirmed store can be reused.
// Datapack names are hard-pinned from env; a client can never widen them.

import { CARDS } from "./cards.js";
import { classify } from "./triage.mjs";

const JSON_HEADERS = { "content-type": "application/json; charset=utf-8" };
const mem = { candidates: new Map(), memories: new Map(), runs: new Map() }; // ephemeral fallback when no D1

function json(body, status = 200) {
  return new Response(JSON.stringify(body, null, 2), { status, headers: JSON_HEADERS });
}
async function sha256(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
function estimateTokens(text) { return Math.max(1, Math.round(String(text).length / 4)); }
function pinned(env) {
  return {
    privateDatapack: env.MEKO_PRIVATE_DATAPACK || "oncesolved-private-hypotheses",
    confirmedDatapack: env.MEKO_CONFIRMED_DATAPACK || "oncesolved-confirmed-memory",
  };
}

// --- storage: D1 when bound, labelled ephemeral memory otherwise ---------
async function dbGetRun(env, runKey) {
  if (env.DB) {
    const r = await env.DB.prepare("SELECT trace_json FROM runs WHERE run_key=?").bind(runKey).first();
    return r ? JSON.parse(r.trace_json) : null;
  }
  return mem.runs.get(runKey) || null;
}
async function dbPutRun(env, runKey, trace) {
  if (env.DB) {
    await env.DB.prepare("INSERT OR IGNORE INTO runs(run_key,ticket_id,triage_rc,decision,trace_json,sha256,created_at) VALUES(?,?,?,?,?,?,?)")
      .bind(runKey, trace.ticket_id || "", trace.triage_rc || "", trace.decision, JSON.stringify(trace), trace.sha256, new Date().toISOString()).run();
  } else mem.runs.set(runKey, trace);
}
async function dbCandidate(env, row) {
  if (env.DB) await env.DB.prepare("INSERT OR IGNORE INTO candidates(id,rc,text,status,created_at) VALUES(?,?,?,?,?)")
    .bind(row.id, row.rc, row.text, row.status, row.created_at).run();
  else mem.candidates.set(row.id, row);
}
async function dbGetCandidate(env, id) {
  if (env.DB) return (await env.DB.prepare("SELECT * FROM candidates WHERE id=?").bind(id).first()) || null;
  return mem.candidates.get(id) || null;
}
async function dbPromote(env, cand) {
  // Idempotent: memories.source_candidate_id is UNIQUE in D1; the Map check
  // gives the same guarantee in the ephemeral fallback. A crash/retry of
  // Promote therefore never creates a duplicate confirmed memory.
  const existing = await dbMemoryByCandidate(env, cand.id);
  if (existing) return { memory: existing, already_promoted: true };
  const row = { id: "mem-" + cand.id, rc: cand.rc, text: cand.text, source_candidate_id: cand.id, promoted_at: new Date().toISOString() };
  if (env.DB) await env.DB.prepare("INSERT OR IGNORE INTO memories(id,rc,text,source_candidate_id,promoted_at) VALUES(?,?,?,?,?)")
    .bind(row.id, row.rc, row.text, row.source_candidate_id, row.promoted_at).run();
  else mem.memories.set(row.id, row);
  if (env.DB) await env.DB.prepare("UPDATE candidates SET status='promoted' WHERE id=?").bind(cand.id).run();
  else if (mem.candidates.has(cand.id)) mem.candidates.get(cand.id).status = "promoted";
  return { memory: row, already_promoted: false };
}
async function dbMemoryByCandidate(env, candidateId) {
  if (env.DB) return (await env.DB.prepare("SELECT * FROM memories WHERE source_candidate_id=?").bind(candidateId).first()) || null;
  return [...mem.memories.values()].find((m) => m.source_candidate_id === candidateId) || null;
}
async function dbMemoryForRc(env, rc) {
  if (env.DB) return (await env.DB.prepare("SELECT * FROM memories WHERE rc=?").bind(rc).first()) || null;
  return [...mem.memories.values()].find((m) => m.rc === rc) || null;
}
async function dbAllMemories(env) {
  if (env.DB) { const r = await env.DB.prepare("SELECT * FROM memories ORDER BY promoted_at").all(); return r.results || []; }
  return [...mem.memories.values()];
}

// --- Meko MCP (optional, hard-pinned) --------------------------------------
// Only called when MEKO_MCP_URL + MEKO_TOKEN are configured as Worker
// secrets. The datapack is taken from env, never from the request body.
async function mekoContextSearch(env, query) {
  const { confirmedDatapack } = pinned(env);
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), 8000);
  try {
    const res = await fetch(env.MEKO_MCP_URL, {
      method: "POST",
      headers: { "content-type": "application/json", authorization: "Bearer " + env.MEKO_TOKEN },
      signal: ctrl.signal,
      body: JSON.stringify({
        jsonrpc: "2.0", id: 1, method: "tools/call",
        params: { name: "context_search", arguments: { query, datapack_id: confirmedDatapack, limit: 5 } },
      }),
    });
    clearTimeout(t);
    if (!res.ok) return { ok: false, error: "meko_http_" + res.status };
    return { ok: true, result: await res.json() };
  } catch (e) { clearTimeout(t); return { ok: false, error: String(e && e.message || e) }; }
}

// --- Gemini (optional): real usageMetadata when a key is configured -------
async function geminiDraft(env, prompt) {
  const model = env.GEMINI_MODEL || "gemini-2.5-flash-lite";
  const url = "https://generativelanguage.googleapis.com/v1beta/models/" + model + ":generateContent";
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), 15000);
  try {
    const res = await fetch(url, {
      method: "POST", signal: ctrl.signal,
      headers: { "content-type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
      body: JSON.stringify({ contents: [{ parts: [{ text: prompt }] }] }),
    });
    clearTimeout(t);
    if (!res.ok) return { ok: false, error: "gemini_http_" + res.status };
    const data = await res.json();
    const text = data?.candidates?.[0]?.content?.parts?.map((p) => p.text || "").join("") || "";
    return { ok: true, text, usage: data.usageMetadata || null };
  } catch (e) { clearTimeout(t); return { ok: false, error: String(e && e.message || e) }; }
}

// --- core pipeline ----------------------------------------------------------
async function runTicket(env, body) {
  const text = String(body.text || "").trim();
  if (!text) return json({ error: "text_required" }, 400);
  const started = (typeof performance !== "undefined" ? performance.now() : Date.now());
  const tri = classify(CARDS, text);
  const card = CARDS.find((c) => c.id === tri.rc_id) || null;
  // Idempotency / crash-resume: same run_key returns the stored trace.
  const runKey = String(body.run_id || body.idempotency_key || "").trim() || ("auto-" + await sha256(text + "|" + (tri.rc_id || "none")));
  const existing = await dbGetRun(env, runKey);
  if (existing) return json({ ...existing, resumed: true, note: "run_id already completed — returned stored trace, nothing re-run or duplicated" });

  const steps = ["triage"];
  const { privateDatapack, confirmedDatapack } = pinned(env);
  let meko = { configured: false };
  if (env.MEKO_MCP_URL && env.MEKO_TOKEN && card) {
    steps.push("context_search(confirmed_datapack_only)");
    meko = { configured: true, ...(await mekoContextSearch(env, card.title_en + " " + (card.decisive_en || []).slice(0, 2).join(" "))) };
  } else steps.push("search_confirmed_memory");

  const promoted = card && tri.decisive ? await dbMemoryForRc(env, card.id) : null;
  // Lookalike guard evidence: promoted fixes for other RCs are never reused.
  const all = await dbAllMemories(env);
  const wrongAvoided = all.map((m) => m.rc).filter((rc) => card && rc !== card.id);

  let decision, answer, promptText, tokenSource = "estimate_chars_div_4", geminiUsage = null;
  if (promoted) {
    steps.push("reuse_promoted_memory", "exact_signature_check");
    decision = "warm_reuse";
    promptText = "Ticket: " + text + "\nApproved fix " + card.id + ": " + promoted.text;
    answer = "Reused human-approved fix " + card.id + " (" + card.title_en + "). " + promoted.text + " (Source: confirmed memory " + promoted.id + ".)";
  } else {
    steps.push("kb_solve");
    const kb = card ? card.kb_excerpt || "" : "";
    promptText = "Ticket: " + text + "\nKnowledge base:\n" + kb;
    if (card && tri.decisive) {
      decision = "cold_escalate";
      answer = "No approved fix for " + card.id + " (" + card.title_en + ") yet. From the product docs: " + kb.slice(0, 500) +
        " This ticket is logged as a private hypothesis for a specialist to draft a fix; nothing is shared until a human promotes it.";
    } else {
      decision = "escalate_no_decisive_signature";
      answer = "No decisive signature matched, so no memory reuse was attempted (lookalike guard). Escalating to a human specialist with the full ticket context.";
    }
    if (decision === "cold_escalate" && card) {
      // Real private-hypothesis write (two-governed-datapack lesson): the
      // candidate lands in the PRIVATE store only. It cannot be reused by
      // any agent until a human promotes it via /api/promote.
      const candId = "cand-" + (await sha256(card.id + "|" + answer)).slice(0, 16);
      await dbCandidate(env, { id: candId, rc: card.id, text: card.memory_text, status: "private_pending_human_promotion", created_at: new Date().toISOString() });
      steps.push("draft_private_hypothesis", "escalate_to_human");
      var coldCandidateId = candId;
    }
    if (env.GEMINI_API_KEY && card) {
      const g = await geminiDraft(env, promptText + "\nDraft a concise support reply using only the knowledge above; do not invent account actions.");
      if (g.ok && g.text) { steps.push("gemini_draft"); answer = g.text; geminiUsage = g.usage; tokenSource = "gemini_usageMetadata"; }
      else promptText += "\n[gemini_unavailable: " + (g.error || "unknown") + "]";
    }
  }

  const trace = {
    run_id: runKey,
    ticket_id: body.ticket_id || null,
    triage_rc: tri.rc_id,
    triage_best_rc: tri.best_rc || null,
    triage_language: tri.language,
    triage_decisive: tri.decisive,
    triage_scores: tri.scores,
    steps, step_count: steps.length,
    decision,
    answer,
    citation: promoted ? { memory_id: promoted.id, root_cause: card.id } : null,
    private_candidate_id: (typeof coldCandidateId !== "undefined" ? coldCandidateId : null),
    wrong_reuse_avoided_rcs: [...new Set(wrongAvoided)],
    datapacks: { private_hypotheses: privateDatapack, confirmed_memory: confirmedDatapack },
    meko_search: env.MEKO_MCP_URL && env.MEKO_TOKEN ? { configured: true, ok: !!makoOk(meko) } : { configured: false, note: "MEKO_MCP_URL/MEKO_TOKEN secrets not set — searched confirmed store in D1/memory, labelled honestly" },
    tokens: geminiUsage ? { source: tokenSource, usageMetadata: geminiUsage, total: geminiUsage.totalTokenCount ?? null }
                         : { source: tokenSource, estimate: estimateTokens(promptText), prompt_chars: promptText.length },
    elapsed_ms: Math.round(((typeof performance !== "undefined" ? performance.now() : Date.now()) - started) * 100) / 100,
    backend: env.DB ? "worker+d1" : "worker+ephemeral_memory(no_d1_binding)",
    storage: env.DB ? "d1" : "ephemeral_isolate",
  };
  trace.sha256 = await sha256(JSON.stringify(trace));
  await dbPutRun(env, runKey, trace);
  return json(trace);
}
function makoOk(m) { return m && m.ok; }

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;
    try {
      if (path === "/api/health") {
        const { privateDatapack, confirmedDatapack } = pinned(env);
        return json({ ok: true, service: "oncesolved", storage: env.DB ? "d1" : "ephemeral_memory(no_d1_binding)",
          meko_datapacks: { private_hypotheses: privateDatapack, confirmed_memory: confirmedDatapack },
          meko_mcp_configured: !!(env.MEKO_MCP_URL && env.MEKO_TOKEN),
          gemini_configured: !!env.GEMINI_API_KEY, gemini_model: env.GEMINI_MODEL || "(default in code)" });
      }
      if (path === "/api/run" && request.method === "POST") return runTicket(env, await request.json().catch(() => ({})));
      if (path === "/api/candidates" && request.method === "POST") {
        const body = await request.json().catch(() => ({}));
        const text = String(body.text || "").trim(); const rc = String(body.rc || "").trim();
        if (!text || !rc || !CARDS.some((c) => c.id === rc)) return json({ error: "valid_text_and_rc_required" }, 400);
        const row = { id: "cand-" + (await sha256(rc + "|" + text)).slice(0, 16), rc, text, status: "private_pending_human_promotion", created_at: new Date().toISOString() };
        await dbCandidate(env, row);
        return json({ ...row, datapack: pinned(env).privateDatapack, note: "Private hypothesis only — not searchable as a fix until a human promotes it." });
      }
      if (path === "/api/promote" && request.method === "POST") {
        const body = await request.json().catch(() => ({}));
        const cand = await dbGetCandidate(env, String(body.candidate_id || ""));
        if (!cand) return json({ error: "candidate_not_found" }, 404);
        const r = await dbPromote(env, cand);
        return json({ status: "promoted", already_promoted: r.already_promoted, memory: r.memory, datapack: pinned(env).confirmedDatapack });
      }
      if (path === "/api/memories") return json({ memories: await dbAllMemories(env), datapack: pinned(env).confirmedDatapack });
      if (path === "/api/verify" && request.method === "POST") {
        const body = await request.json().catch(() => ({}));
        const trace = body.trace || body; const claimed = trace.sha256; if (!claimed) return json({ error: "trace_sha256_required" }, 400);
        const copy = { ...trace }; delete copy.sha256; delete copy.resumed;
        // Traces served by /api/run hash the object without sha256 but with
        // resumed absent; recompute over the same canonical subset we stored.
        const recomputed = await sha256(JSON.stringify(copy));
        return json({ claimed, recomputed, match: recomputed === claimed, note: "Hash covers the trace JSON exactly as returned by /api/run (minus sha256/resumed)." });
      }
      if (path.startsWith("/api/")) return json({ error: "not_found" }, 404);
      if (env.ASSETS) return env.ASSETS.fetch(request);
      return json({ ok: true, service: "oncesolved", note: "API only — static assets not bound in this environment. Try /api/health" });
    } catch (e) {
      return json({ error: "internal", detail: String(e && e.message || e) }, 500);
    }
  },
};

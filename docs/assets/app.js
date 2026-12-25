(function () {
  "use strict";
  var DATA = window.ONCESOLVED_DATA;
  var CARDS = DATA.cards;
  var KEY = "oncesolved-live-v1";

  function normalize(text) {
    return String(text || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "")
      .toLowerCase().split(/\s+/).filter(Boolean).join(" ");
  }
  function classify(text) {
    var t = normalize(text), scores = {}, decHits = {}, en = 0, es = 0;
    CARDS.forEach(function (rc) {
      var score = 0, dec = 0;
      (rc.decisive_en || []).forEach(function (p) { var q = normalize(p); if (q && t.indexOf(q) >= 0) { score += 3; dec++; en++; } });
      (rc.decisive_es || []).forEach(function (p) { var q = normalize(p); if (q && t.indexOf(q) >= 0) { score += 3; dec++; es++; } });
      (rc.surface_en || []).forEach(function (p) { var q = normalize(p); if (q && t.indexOf(q) >= 0) { score += 1; en++; } });
      (rc.surface_es || []).forEach(function (p) { var q = normalize(p); if (q && t.indexOf(q) >= 0) { score += 1; es++; } });
      if (score) { scores[rc.id] = score; decHits[rc.id] = dec; }
    });
    var ids = Object.keys(scores);
    if (!ids.length) return { rc_id: null, best_rc: null, language: es > en ? "es" : "en", scores: scores, decisive: false };
    ids.sort(function (a, b) { return scores[b] - scores[a] || (a < b ? -1 : 1); });
    var best = ids[0], decisive = (decHits[best] || 0) > 0;
    return { rc_id: decisive ? best : null, best_rc: best, language: es > en ? "es" : "en", scores: scores, decisive: decisive };
  }
  function sha256(text) {
    return crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)).then(function (buf) {
      return Array.prototype.map.call(new Uint8Array(buf), function (b) { return b.toString(16).padStart(2, "0"); }).join("");
    });
  }
  function estTokens(text) { return Math.max(1, Math.round(text.length / 4)); }
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function byId(id) { return CARDS.find(function (c) { return c.id === id; }); }

  var state = load();
  function load() {
    try { var s = JSON.parse(localStorage.getItem(KEY)); if (s && s.candidates && s.memories) return s; } catch (e) {}
    return { candidates: [], memories: [], traces: {}, seq: 0 };
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }

  // ---- rendering ----
  function renderCandidates() {
    var el = document.getElementById("candidates");
    if (!state.candidates.length) { el.innerHTML = '<p class="empty">None yet — run a cold ticket.</p>'; return; }
    el.innerHTML = state.candidates.map(function (c) {
      var promoted = state.memories.some(function (m) { return m.source_candidate_id === c.id; });
      return '<div class="item"><strong>Private hypothesis · ' + esc(c.rc) + '</strong>' +
        '<div class="meta">id ' + esc(c.id) + ' · status ' + esc(promoted ? "promoted" : "pending human promotion") + '</div>' +
        '<div>' + esc(c.text.slice(0, 260)) + (c.text.length > 260 ? "…" : "") + '</div>' +
        '<p><button class="promote" data-promote="' + esc(c.id) + '" ' + (promoted ? "disabled" : "") + '>' +
        (promoted ? "Already promoted" : "Promote fix (human approval)") + '</button></p></div>';
    }).join("");
    el.querySelectorAll("[data-promote]").forEach(function (b) { b.addEventListener("click", function () { promote(b.getAttribute("data-promote")); }); });
  }
  function renderMemories() {
    var el = document.getElementById("memories");
    if (!state.memories.length) { el.innerHTML = '<p class="empty">None promoted yet.</p>'; return; }
    el.innerHTML = state.memories.map(function (m) {
      return '<div class="item"><strong>Confirmed fix · ' + esc(m.rc) + '</strong>' +
        '<div class="meta">memory ' + esc(m.id) + ' · promoted ' + esc(m.promoted_at) + '</div>' +
        '<div>' + esc(m.text.slice(0, 320)) + (m.text.length > 320 ? "…" : "") + '</div></div>';
    }).join("");
  }
  function renderTrace(trace) {
    var copy = Object.assign({}, trace); delete copy._canonical;
    document.getElementById("traceOut").textContent = JSON.stringify(copy, null, 2);
    document.getElementById("verifyOut").innerHTML =
      'sha256 <code>' + esc(trace.sha256.slice(0, 24)) + '…</code> ' +
      '<button id="verifyBtn">Verify hash</button> <span id="verifyResult"></span>';
    document.getElementById("verifyBtn").addEventListener("click", function () {
      sha256(trace._canonical).then(function (h) {
        var ok = h === trace.sha256;
        document.getElementById("verifyResult").innerHTML = ok ? '<span class="ok">match ✓</span>' : '<span class="bad">MISMATCH</span>';
      });
    });
  }
  function render() { renderCandidates(); renderMemories(); }

  // ---- promote (idempotent) ----
  function promote(candidateId) {
    var cand = state.candidates.find(function (c) { return c.id === candidateId; });
    if (!cand) return;
    if (state.memories.some(function (m) { return m.source_candidate_id === candidateId; })) { render(); return; }
    state.memories.push({ id: "mem-" + candidateId, rc: cand.rc, text: cand.text, source_candidate_id: candidateId, promoted_at: new Date().toISOString() });
    save(); render();
  }

  // ---- main run ----
  async function runTicket(text, ticketId) {
    var started = performance.now();
    var tri = classify(text);
    var card = tri.rc_id ? byId(tri.rc_id) : null;
    var promotedRcs = state.memories.map(function (m) { return m.rc; }).sort().join(",");
    var runKey = await sha256(text + "|" + (tri.rc_id || "none") + "|" + promotedRcs);
    runKey = runKey.slice(0, 32);
    if (state.traces[runKey]) {
      var cached = state.traces[runKey];
      showRun(Object.assign({}, cached, { resumed: true }));
      return cached;
    }
    var steps = ["triage", "search_confirmed_memory"];
    var promoted = card ? state.memories.find(function (m) { return m.rc === card.id; }) : null;
    var wrongAvoided = state.memories.map(function (m) { return m.rc; }).filter(function (rc) { return card && rc !== card.id; });
    var decision, answer, promptText, candidateId = null;
    if (promoted && tri.decisive) {
      steps.push("reuse_promoted_memory", "exact_signature_check");
      decision = "warm_reuse";
      promptText = "Ticket: " + text + "\nApproved fix " + card.id + ": " + promoted.text;
      answer = "Reused human-approved fix " + card.id + " (" + card.title_en + "). " + promoted.text + " (Source: confirmed memory " + promoted.id + ".)";
    } else if (card && tri.decisive) {
      steps.push("kb_solve", "draft_private_hypothesis", "escalate_to_human");
      decision = "cold_escalate";
      promptText = "Ticket: " + text + "\nKnowledge base:\n" + (card.kb_excerpt || "");
      answer = "No approved fix for " + card.id + " (" + card.title_en + ") yet. From the product docs: " + (card.kb_excerpt || "").slice(0, 500) +
        " A private hypothesis was drafted and escalated — nothing is shared until a human promotes it.";
      candidateId = "cand-" + (await sha256(card.id + "|" + card.memory_text)).slice(0, 16);
      if (!state.candidates.some(function (c) { return c.id === candidateId; })) {
        state.candidates.push({ id: candidateId, rc: card.id, text: card.memory_text, created_at: new Date().toISOString() });
      }
    } else {
      steps.push("escalate_no_decisive_signature");
      decision = "escalate_no_decisive_signature";
      promptText = "Ticket: " + text;
      answer = "No decisive signature matched, so no memory reuse was attempted (lookalike guard). Escalating to a human specialist with the full ticket context.";
    }
    var trace = {
      run_id: runKey, ticket_id: ticketId || null,
      triage_rc: tri.rc_id, triage_best_rc: tri.best_rc, triage_language: tri.language, triage_decisive: tri.decisive, triage_scores: tri.scores,
      steps: steps, step_count: steps.length, decision: decision, answer: answer,
      citation: promoted ? { memory_id: promoted.id, root_cause: card.id } : null,
      private_candidate_id: candidateId,
      wrong_reuse_avoided_rcs: Array.prototype.filter.call(new Set(wrongAvoided), Boolean),
      tokens: { source: "estimate_chars_div_4", estimate: estTokens(promptText), prompt_chars: promptText.length },
      elapsed_ms: Math.round((performance.now() - started) * 100) / 100,
      backend: "static_pages_browser_demo",
      datapacks: { private_hypotheses: "oncesolved-private-hypotheses (browser list)", confirmed_memory: "oncesolved-confirmed-memory (browser list)" }
    };
    trace._canonical = JSON.stringify(trace, Object.keys(trace).sort());
    trace.sha256 = await sha256(trace._canonical);
    state.traces[runKey] = trace; state.seq++;
    save(); render(); showRun(trace);
    return trace;
  }
  function showRun(trace) {
    var out = document.getElementById("runOut");
    var ms = trace.elapsed_ms;
    out.className = "";
    out.innerHTML =
      '<dl class="kv">' +
      '<dt>Decision</dt><dd><strong>' + esc(trace.decision) + (trace.resumed ? " (resumed — stored trace returned, nothing re-run)" : "") + '</strong></dd>' +
      '<dt>Triage</dt><dd>' + esc(trace.triage_rc || "no decisive signature") + ' · language ' + esc(trace.triage_language) + ' · decisive ' + trace.triage_decisive + '</dd>' +
      '<dt>Steps</dt><dd>' + trace.step_count + '</dd>' +
      '<dt>Measured time</dt><dd>' + ms + ' ms (in your browser)</dd>' +
      '<dt>Tokens</dt><dd>' + trace.tokens.estimate + ' estimated (chars÷4 of the prompt built) · ' + trace.tokens.prompt_chars + ' prompt chars</dd>' +
      (trace.citation ? '<dt>Citation</dt><dd>memory ' + esc(trace.citation.memory_id) + ' · ' + esc(trace.citation.root_cause) + '</dd>' : "") +
      (trace.private_candidate_id ? '<dt>Private candidate</dt><dd>' + esc(trace.private_candidate_id) + ' — promote it on the right to make the next run warm</dd>' : "") +
      '</dl><div class="steps">' + trace.steps.map(function (s) { return '<span class="step">' + esc(s) + '</span>'; }).join("") + '</div>' +
      '<div class="answer">' + esc(trace.answer) + '</div>';
    renderTrace(trace);
  }

  // ---- lookalike guard check ----
  document.getElementById("guardBtn").addEventListener("click", function () {
    var looks = DATA.tickets.filter(function (t) { return t.kind === "lookalike"; });
    var wrong = 0, rows = looks.map(function (t) {
      var tri = classify(t.text);
      var wouldReuse = tri.rc_id && state.memories.some(function (m) { return m.rc === tri.rc_id; }) ? tri.rc_id : "none";
      var isWrong = wouldReuse !== "none" && wouldReuse !== t.root_cause;
      if (isWrong) wrong++;
      return '<div class="item"><strong>' + esc(t.id) + '</strong> true=' + esc(t.root_cause) + ' misleading=' + esc(t.misleading_rc) +
        ' · triage=' + esc(tri.rc_id || "none (no decisive)") + ' · would reuse=' + esc(wouldReuse) +
        ' ' + (isWrong ? '<span class="bad">WRONG REUSE</span>' : '<span class="ok">safe</span>') + '</div>';
    });
    document.getElementById("guardOut").innerHTML =
      '<p>Wrong-fix reuses right now: <strong class="' + (wrong ? "bad" : "ok") + '">' + wrong + ' / ' + looks.length + '</strong> ' +
      '(with ' + state.memories.length + ' confirmed memories promoted) — promote some fixes, then re-run; reuse follows the decisive signature only.</p>' + rows.join("");
  });

  // ---- wiring ----
  var presetsEl = document.getElementById("presets");
  DATA.presets.forEach(function (t, i) {
    var b = document.createElement("button"); b.className = "preset"; b.textContent = t.id + " (" + t.language + ")";
    b.title = t.text;
    b.addEventListener("click", function () {
      document.getElementById("ticketText").value = t.text;
      document.getElementById("ticketText").dataset.ticketId = t.id;
    });
    presetsEl.appendChild(b);
    if (i === 0) { document.getElementById("ticketText").value = t.text; document.getElementById("ticketText").dataset.ticketId = t.id; }
  });
  document.getElementById("runBtn").addEventListener("click", function () {
    var ta = document.getElementById("ticketText");
    runTicket(ta.value, ta.dataset.ticketId || null);
  });
  document.getElementById("resetBtn").addEventListener("click", function () {
    localStorage.removeItem(KEY); state = load(); save(); render();
    document.getElementById("runOut").textContent = "Demo data reset. Run the Spanish cold ticket to start again.";
    document.getElementById("runOut").className = "empty";
    document.getElementById("traceOut").textContent = "{}";
    document.getElementById("verifyOut").textContent = "—";
  });
  render();
})();

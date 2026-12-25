// Deterministic multilingual triage signature — JS port of oncesolved/triage.py.
// Decisive phrases (weight 3) outweigh surface words (weight 1). This is the
// lookalike guard: mentioning a topic is not enough to reuse that fix.

export function normalize(text) {
  return String(text || "")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean)
    .join(" ");
}

export function classify(cards, text) {
  const t = normalize(text);
  const scores = {};
  const decisiveHits = {};
  const matched = [];
  let en = 0, es = 0;
  for (const rc of cards) {
    let score = 0, dec = 0;
    for (const p of rc.decisive_en || []) {
      const phrase = normalize(p);
      if (phrase && t.includes(phrase)) { score += 3; dec += 1; en += 1; matched.push(rc.id + ":en:" + phrase); }
    }
    for (const p of rc.decisive_es || []) {
      const phrase = normalize(p);
      if (phrase && t.includes(phrase)) { score += 3; dec += 1; es += 1; matched.push(rc.id + ":es:" + phrase); }
    }
    for (const p of rc.surface_en || []) { const phrase = normalize(p); if (phrase && t.includes(phrase)) { score += 1; en += 1; } }
    for (const p of rc.surface_es || []) { const phrase = normalize(p); if (phrase && t.includes(phrase)) { score += 1; es += 1; } }
    if (score) { scores[rc.id] = score; decisiveHits[rc.id] = dec; }
  }
  const language = es > en ? "es" : "en";
  const entries = Object.entries(scores);
  if (!entries.length) return { rc_id: null, language, scores, matched, decisive: false };
  entries.sort((a, b) => (b[1] - a[1]) || (a[0] < b[0] ? -1 : 1));
  const bestRc = entries[0][0];
  const decisive = (decisiveHits[bestRc] || 0) > 0;
  return { rc_id: decisive ? bestRc : null, best_rc: bestRc, language, scores, matched, decisive };
}

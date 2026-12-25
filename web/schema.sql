-- OnceSolved D1 schema. Two governed stores stay separate:
-- candidates = PRIVATE hypotheses (never reused as fixes)
-- memories   = CONFIRMED, human-promoted fixes (the only reusable store)
CREATE TABLE IF NOT EXISTS runs (
  run_key TEXT PRIMARY KEY,
  ticket_id TEXT, triage_rc TEXT, decision TEXT,
  trace_json TEXT NOT NULL, sha256 TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS candidates (
  id TEXT PRIMARY KEY, rc TEXT NOT NULL, text TEXT NOT NULL,
  status TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS memories (
  id TEXT PRIMARY KEY, rc TEXT NOT NULL, text TEXT NOT NULL,
  source_candidate_id TEXT NOT NULL UNIQUE, promoted_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_memories_rc ON memories(rc);

# OnceSolved live deployment — exact blockers and steps

## What is live without any secrets
- **GitHub Pages judge demo** (`docs/`, pushed on `main`, Pages source `/docs`):
  a real interactive page judges can open. It runs the full
  Cold → private hypothesis → human Promote → Warm reuse loop, the
  lookalike guard check, SHA-256 trace verification, reload/resume
  persistence and idempotent re-runs — measured in the browser.
  Token figures there are a labelled chars/4 estimate.
- **Local Meko benchmark**: real Meko 1.20261215.0 on the build machine;
  fresh datapacks per arm; results in `results/benchmark.json`.

## What is NOT deployed, and the exact missing secrets
The Cloudflare Worker in `web/` is written, unit-tested, and exercises the
same pipeline against D1. It is **not** on a `workers.dev` URL because no
Cloudflare credential is available in this environment. To deploy it, Vikash
supplies ONLY through secure channels (never chat, never committed):
`npx wrangler login` (or a Cloudflare API token in the secure env), then:

```bash
cd web
npx wrangler d1 create oncesolved          # fill database_id in wrangler.toml
npx wrangler d1 execute oncesolved --file=schema.sql
npx wrangler secret put GEMINI_API_KEY     # enables real usageMetadata tokens
npx wrangler secret put MEKO_MCP_URL       # e.g. https://mcp.mekodata.ai/mcp
npx wrangler secret put MEKO_TOKEN         # enables pinned context_search
npx wrangler deploy
curl https://oncesolved.<account>.workers.dev/api/health   # verify before claiming live
```

Without `GEMINI_API_KEY`, `/api/health` reports `gemini_configured:false`
and tokens stay a labelled estimate. Without `MEKO_MCP_URL`/`MEKO_TOKEN`,
search runs against the confirmed D1/memory store and says so in every trace
(`meko_search.configured:false`). Nothing is faked either way.

## Two governed stores (the CrossTrail-style lesson, our own build)
- Private: `oncesolved-private-hypotheses` — agent drafts live here; never reused.
- Confirmed: `oncesolved-confirmed-memory` — only human-promoted fixes; the only
  store search-before-solving may reuse, and only on an exact RC signature match.
Promotion is idempotent (`UNIQUE(source_candidate_id)` in D1; candidate-id
check in the static demo), so a crash/retry of Promote cannot duplicate memory.

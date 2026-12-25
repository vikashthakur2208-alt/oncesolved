# OnceSolved — Never Solve It Twice (global)

A support agent for a global online store that remembers every
human-approved fix, so the same problem is never solved twice — in any
language. Built for **ContextCon — Challenge 2: Never Solve It Twice**,
solo, on **Meko + YugabyteDB** (Meko is Yugabyte's context engine).

> If one agent fixed it yesterday, every agent knows it today.

## Live upgrade (verified)

- **Live judge demo:** https://vikashthakur2208-alt.github.io/oncesolved/
  (GitHub Pages from `docs/`; verified opened and run in a real browser —
  Spanish cold ticket: `cold_escalate`, RC01, 5 steps, 0.8 ms measured
  in-page, token figure a labelled chars/4 estimate, private candidate
  drafted; one-click Promote; same ticket again: `warm_reuse`, 4 steps,
  0.6 ms, memory citation, SHA-256 verify match; lookalike guard 0/6 wrong
  reuses with RC01 promoted. A reload restores state from localStorage and
  re-running the same ticket in the same state returns the stored trace —
  crash/resume + idempotency, nothing duplicates.)
- **New demo video (1:53.6, 113.6 s verified by ffprobe):**
  https://github.com/vikashthakur2208-alt/oncesolved/releases/tag/live-demo-v2
  (MP4 asset `OnceSolved-live-demo.mp4`, recorded from the live page;
  builder: `scripts/make_live_demo_video.py`)
- **Cloudflare Worker live path (`web/`):** written and unit-tested
  (`node --test web/test/triage.test.mjs`, 4/4; pipeline exercised locally
  cold 5 steps → promote → warm 4 steps, lookalike RC02 correctly not
  reusing RC01). It is **not deployed to workers.dev yet** — exact blocker:
  no Cloudflare/Gemini/Meko-Cloud secrets exist in this build environment.
  `LIVE_DEPLOY.md` lists the secure deploy steps; `/api/health` reports
  `configured:false` until secrets are set, and token figures then stay a
  labelled estimate instead of real Gemini `usageMetadata` (recorded by the
  Worker code path when `GEMINI_API_KEY` is present — not yet run live).
- **Two governed stores:** private hypotheses
  (`oncesolved-private-hypotheses`, never reused as fixes) vs confirmed
  memory (`oncesolved-confirmed-memory`, human-promoted only, exact-RC
  guard). Lessons applied from peer entries' *product shape* only — no
  competitor code, copy, branding or numbers are used anywhere here.

### Meko coverage — honest status

| Surface | OnceSolved status |
|---|---|
| Datapacks | Python: one fresh datapack per run/arm (real local Meko). Worker pins two governed datapacks (private/confirmed) from env; Pages demo keeps two separate browser stores, labelled as such |
| `context_search` | Python: real MCP before solving. Worker: MCP call to the pinned confirmed datapack only when `MEKO_MCP_URL`+`MEKO_TOKEN` secrets exist (trace says `configured:false` otherwise; D1/memory search labelled) |
| Knowledge base | 12 docs uploaded via `meko-cli` (Python path); Worker embeds the same KB excerpts from `data/kb/` |
| `memory_add` / `memory_promote` | Python: learnings → human approval → promote → delete on reject. Worker: D1 candidates → idempotent promote (`UNIQUE(source_candidate_id)`). Pages: one-click promote button |
| Conversations / artifacts | Python: one conversation + trace artifact per ticket. Worker/Pages: trace JSON SHA-256 hashed and verifiable (Pages verify clicked live: match) |
| `datapack_describe` / metrics | Python: real, recorded per run |
| `track_token_usage` | **Not implemented** — pending Meko Cloud token; not claimed |
| `selflearning_*` | **Not used** — not claimed |

### Benchmark rerun (this repo, real local Meko)

Latest run saved in `results/benchmark.json` (generated 2026-12-25 19:50
build-machine time; two fresh datapacks, same 30 test tickets both arms):

| Arm | Correct | Avg steps | Avg ms | Avg prompt-token estimate | Wrong RC reused | Escalations | Reuses |
|---|---|---|---|---|---|---|---|
| Documents only | 0/30 | 3.0 | 412.5 | 122.7 | 0 | 11 | 0 |
| With memory | 30/30 | 4.0 | 509.3 | 108.1 | 0 | 0 | 30 |

Steps here count the Python pipeline (`reuse_promoted_memory` +
`qa_exact_signature_check` make the warm Python path 4, not fewer — the
claim is correctness/reuse with 0 wrong reuses, not Python latency).
Tokens are labelled chars/4 estimates next to Meko's own `token_savings`
per row in the JSON. Circularity disclosure from the original benchmark
stands unchanged (see below and `docs/BENCHMARK_METHOD.md`).

### Honest comparison with peer ContextCon entries (checked 25–26 Dec 2026)

| | OnceSolved (ours) | ResolveLoop | CrossTrail |
|---|---|---|---|
| Live demo | GitHub Pages — verified run in browser this session; Worker pending secrets | `resolveloop.tito81.workers.dev` returned HTTP 200 when checked | `rickramoso.github.io/crosstrail/` returned HTTP 200 when checked |
| Meko coverage | Local Meko: search, KB, learn/promote, conversations, artifacts, describe. No `track_token_usage`/`selflearning_*` claim | README claims all 8 primitives incl. token tracking + self-learning (not rerun by us) | README claims Meko Cloud dual datapacks, 181 calls (claimed, not rerun by us) |
| Evaluation | 30 controlled tickets, same set both arms, fresh datapacks, 0 wrong reuses; simulated learning disclosed | README-reported cold→warm pair metrics (not rerun by us) | README-claimed 1,800 synthetic events / 45 accounts, 8 attacks + 4 benign lookalikes, precision/recall 100%/100% — **claimed in its README, synthetic data, not rerun or verified by us** |
| Demo length | New video 1:53.6; original 3m14s YouTube | README states 1:52 | README currently links a walkthrough claiming 3m47s; a second supplied video ID's title was verified but its length was not verified in this run |

Peer numbers above are labelled claimed/README-reported where they are not
ours. Our results are only the ones measured in this repo.

## The demo in 30 seconds

1. A **Spanish** ticket arrives: *"me cobraron pero sin pedido"*.
   OnceSolved triages it to the canonical English signature `RC01`
   (payment charged, no order), searches Meko *before* solving — no
   approved fix yet, so it answers from the knowledge base only.
2. An **English** ticket with the same problem arrives. A specialist
   drafts a fix. It is saved in Meko as a *learning* — **not** shared
   memory yet.
3. A human reviewer approves it. Only then is it promoted
   (`memory_promote`) into the datapack's collective memory and indexed
   into the knowledge base.
4. The same Spanish ticket again: triage → `RC01`, search finds the
   English-learned fix, the exact-signature guard passes, and the agent
   **reuses it with a citation** (memory id + root cause).
5. A lookalike ticket that *mentions* a different problem is blocked by
   the guard from reusing the wrong fix.

## How Meko is used (all real, local Meko 1.20261215.0)

| Meko surface | OnceSolved use |
|---|---|
| Datapacks | One datapack per run/environment (`OnceSolved Demo`, fresh datapacks per benchmark arm) |
| `context_search` (MCP) | Search-before-solving across memory + knowledge base + conversations in one call |
| Knowledge base | 12 product-policy docs in `data/kb/` uploaded with `meko-cli upload`; promoted fixes are indexed here too |
| Learnings → `memory_promote` | Drafted fixes start as learnings; promotion happens **only after human approval** |
| Conversations | One Meko conversation per ticket, with input/output/plan recorded |
| Artifacts | One trace JSON artifact per ticket (`trace-<ticket>.json`) |
| `datapack_describe` / metrics | Counts (learnings, collective memory, KB chunks) and Meko's own token-savings estimate are recorded in every run output |

No Meko traces, ids or numbers in this repo are fabricated: benchmark
datapacks are created fresh each run, and per-ticket Meko memory ids,
conversation ids and `token_savings` are saved in `results/benchmark.json`
and `results/demo_trace.json` from the actual run.

## Architecture

```
ticket (any language)
  -> triage.py          deterministic EN/ES decisive-phrase signature -> RC01..RC12
  -> agent.py           search BEFORE solving (context_search)
  -> exact-signature guard   reuse only if promoted fix RC == triage RC
       |-- match    -> reuse promoted memory, cite memory id
       -- no match  -> answer from knowledge-base docs / escalate
  -> learning loop      draft fix -> memory_add (learning)
                        -> human approve -> memory_promote (shared memory)
                        -> human reject  -> memory_delete_by_id
```

* `oncesolved/triage.py` — language-agnostic signature. Decisive phrases
  (weight 3) outweigh surface words (weight 1): this is the lookalike guard.
* `oncesolved/backends.py` — `MekoBackend` (real MCP + `meko-cli`, token read
  at runtime via `meko token`, never stored) and a clearly labelled
  `LocalFallbackBackend` used only for fast unit tests. Every trace records
  `backend`, so fallback output can never pass as Meko evidence.
* `oncesolved/agent.py` — the pipeline above, with per-ticket trace dicts.
* `oncesolved/benchmark.py` — docs-only vs with-memory comparison.
* `oncesolved/server.py` — stdlib web inbox (run tickets, approve/reject, library).
* `oncesolved/spec.py` — the synthetic domain's resolution playbook (data).

## Dataset

42 synthetic tickets for a fictional global online store
(`data/tickets.json`, generated by `scripts/generate_data.py`):

- 12 root causes × 3 variants = 36: an English **learning** ticket, an
  English **repeat**, and a **Spanish repeat** of the same problem.
- 6 **lookalikes**: surface words point at a different root cause than the
  decisive signature (e.g. a promo-code rejection that asks for a refund).

Root causes: charged-but-no-order, double charge, refund-less-than-expected,
refund-not-received, late delivery, wrong address, damaged item, rejected
promo code, missing OTP, cancelled-but-charged subscription, wrong size,
missing VAT on invoice.

## Benchmark (actual runs, honest limits)

`python -m oncesolved.cli benchmark --backend meko` creates two **fresh**
datapacks, uploads the same 12 KB docs to each, optionally learns the 12
fixes (draft -> simulated human approval -> promote), then solves the same
30 test tickets both ways. It measures, per ticket: correctness (answer
contains the true root cause's key phrases), prompt-token **estimate**
(chars/4 of the prompt actually constructed — labelled an estimate, next to
Meko's own `token_savings` estimate), pipeline steps, and measured time.

> Circularity disclosure: learning-phase fixes are drafted from the
> resolution playbook by a *simulated* specialist and approved by a
> *simulated* reviewer. Test-ticket solving never reads the grading key
> phrases. This mirrors the human-approved loop structure; it does not
> prove an LLM would draft equally good fixes. Full method:
> `docs/BENCHMARK_METHOD.md`. Headline numbers are in `results/benchmark.json`
> from the last real run — read them there, not from this README, so they
> can never go stale or be copied from someone else's repo.

## Run it

Prereqs: Python 3.11+, and for the real backend, Meko:

```bash
curl -fsSL https://mekodata.ai/install.sh | sh   # no-service environments: run the binary directly
meko start                                        # context engine must report ready
export PATH="$HOME/.local/bin:$PATH"              # if you linked meko/meko-cli there
```

```bash
cd OnceSolved
python3 scripts/generate_data.py                  # regenerate data/ from spec.py (optional)

# 60-second guided demo against real Meko (creates datapack "OnceSolved Demo")
python3 -m oncesolved.cli demo --backend meko --datapack "OnceSolved Demo"

# full benchmark (fresh datapacks, deleted afterwards unless --keep-datapacks)
python3 -m oncesolved.cli benchmark --backend meko

# web inbox: run tickets, approve/reject candidates, see the memory library
python3 -m oncesolved.cli serve --backend meko --port 8765   # http://127.0.0.1:8765

# fast offline tests (fallback backend, labelled as such)
python3 -m unittest discover -s tests -v
MEKO_INTEGRATION=1 python3 -m unittest tests.test_meko_integration -v   # real-Meko loop test
```

No third-party Python dependencies — standard library only.

## Repository layout

```
oncesolved/   agent, triage, backends (Meko + labelled fallback), benchmark, CLI, web inbox
data/kb/      12 knowledge-base policy docs (uploaded to Meko verbatim)
data/         cards.json (12 resolution cards), tickets.json (42 tickets)
tests/        triage equivalence, lookalike guard, approval gate, Meko integration
docs/         demo script, benchmark method, architecture notes
results/      demo_trace.json + benchmark.json from the last real runs
presentation/ deck outline (docs/PRESENTATION.md) — PDF/PPTX export for submission
```

## Limitations (stated plainly)

- Triage is deterministic phrase matching for EN/ES in this synthetic
  domain, not a multilingual embedding model. The signature idea is the
  contribution; production would learn signatures with embeddings + QA.
- The benchmark's learning phase is simulated (see disclosure above).
- The web inbox has no auth; it is a local demo surface.
- Meko token figures are Meko's own estimates (1000/KB result, 200/memory);
  our prompt-token figures are chars/4 estimates. Both are labelled.

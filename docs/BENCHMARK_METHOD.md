# Benchmark method

## Question
Does remembering human-approved fixes make repeat support tickets faster,
cheaper (fewer prompt tokens) and more accurate than solving from product
docs alone — including when the repeat ticket is in a different language?

## Setup (actual runs, not copied numbers)
- Backend: real local Meko 1.20261215.0 (`backend: "meko"` in every row).
- Two fresh datapacks per run (`OnceSolved DocsOnly <stamp>`,
  `OnceSolved WithMemory <stamp>`), deleted after the run unless
  `--keep-datapacks`. The same 12 KB docs (`data/kb/`) are uploaded to both.
- Test tickets (30): 12 English repeats + 12 Spanish repeats + 6 lookalikes.
  Learning tickets (12, English first occurrences) are used only in the
  with-memory arm's learning phase.

## Arms
- **Docs-only**: triage still runs; search is `context_search` with
  `force_source=knowledge_base` on the raw ticket text; the answer is built
  from the top knowledge-base chunks. No memory is ever written.
- **With-memory**: learning phase first — for each learning ticket a
  candidate fix is drafted, saved with `memory_add` (a Meko *learning*),
  approved by a simulated human reviewer, and `memory_promote`d into
  collective memory (which also indexes it into the knowledge base).
  Test tickets then search all sources with the canonical English signature
  query; reuse requires an exact root-cause match (lookalike guard).

## Measures (per ticket, stored in results/benchmark.json)
- `correct`: answer text contains **all** key phrases of the true root
  cause (`partial`: at least one). Key phrases live in the playbook and are
  used only for grading, never by the solver.
- `prompt_tokens_estimate`: **estimate**, `len(prompt_text)/4`, where
  `prompt_text` is the exact string constructed for that ticket's solve.
- `meko_token_savings`: Meko's own per-search estimate from `context_search`
  (1000 tokens/KB result, 200/memory), kept verbatim per row.
- `step_count` / `steps`: pipeline steps executed.
- `elapsed_ms_agent` (inside solve) and `wall_seconds_run` (around solve).
- `wrong_rc_reused`: a reuse whose cited root cause != true root cause.
- Datapack `describe` counts and REST metrics are saved for both arms.

## Circularity disclosure (the honest caveat)
Learning-phase candidate fixes are drafted from the resolution playbook by a
simulated specialist and approved by a simulated reviewer. That mirrors the
shape of the human-approved loop but is simulated: this benchmark does not
show that an LLM would draft equally good first fixes unaided. What it does
show is the value of the *reuse* mechanism — search-before-solving, exact
signature guard, cross-language reuse, and promoted-memory indexing — once
a fix exists. Competitor-style claims copied from other repos are not used;
every number above comes from the run that produced `benchmark.json`.

## Solver note
The docs-only arm is an *extractive* prototype solver: it answers from the
top knowledge-base chunk verbatim. A production LLM given the same docs
would do better than 0/30; the benchmark therefore measures the reuse
mechanism (search, guard, promotion, cross-language signature) in this
prototype, not an upper bound on docs-only LLM performance. Token and
time figures are likewise for this prototype's prompts.

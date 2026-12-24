# OnceSolved — presentation deck outline (export to PDF/PPTX for the form)

1. **Title** — OnceSolved: Never Solve It Twice. Global support memory for every agent, in every language. ContextCon Challenge 2.
2. **The problem** — the same ticket re-solved tomorrow, in another language, by another agent. Cost: time, tokens, inconsistent answers.
3. **The idea** — search before solving; learn from every fix; learn from people (human approval); prove reuse with citations.
4. **Architecture** — ticket (any language) → triage signature (RC01–RC12) → Meko `context_search` (memory + KB + conversations) → exact-signature guard → reuse or KB-solve → draft → human approve → `memory_promote`.
5. **Meko at the core** — datapacks; knowledge base (12 docs uploaded); learnings vs promoted collective memory; conversations per ticket; trace artifacts; describe/metrics counts. Real ids from the demo run.
6. **Walkthrough** — Spanish ticket (no fix yet) → English learning ticket → approval/promotion → same Spanish ticket reuses the English fix with citation.
7. **Lookalike guard** — LA03: surface says RC01, signature says RC02, wrong fix blocked and recorded.
8. **Benchmark** — fresh-datapack docs-only vs with-memory on 30 test tickets: accuracy, prompt-token estimate (labelled), steps, time; English/Spanish/lookalike splits; Meko token_savings per row. Numbers from `results/benchmark.json` of the submitted run.
9. **Honest limits** — simulated specialist/reviewer in the learning phase; deterministic EN/ES triage in this synthetic domain; estimate-labelled tokens.
10. **Close** — if one agent fixed it yesterday, every agent knows it today. Repo + demo video links.

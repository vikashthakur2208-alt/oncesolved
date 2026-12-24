# Demo script (under 5 minutes, English narration)

Total target ≈ 3:30. On screen: terminal running the real CLI against a
fresh `OnceSolved Demo` datapack, plus the benchmark table at the end.

1. **(0:00) Title — OnceSolved: never solve it twice.** "Support teams
   re-solve the same ticket in every language, every day. OnceSolved gives
   every agent one shared memory: if one agent fixed it yesterday, every
   agent knows it today."
2. **(0:25) Search before solving.** Run the demo. A Spanish ticket arrives
   (`T01-REPEAT-ES`). Show triage → `RC01`, `context_search` runs *before*
   any answer, decision = knowledge-base solve because nothing is approved
   yet. "It searched first — and honestly found no shared fix."
3. **(1:05) Learn from people.** The English version of the same problem
   (`T01-LEARN`) is solved; a fix is drafted and saved as a Meko *learning*.
   Show "promoted RC01 before approval: None". Then a human approves →
   `memory_promote` → promoted into collective memory and indexed as
   knowledge. "Unapproved text never becomes shared memory."
4. **(1:50) Cross-language reuse.** The *same Spanish ticket* again:
   triage maps it to the same English signature `RC01`, search finds the
   English-learned fix, decision = reuse, answer cites the Meko memory id.
   "Learned in English, reused in Spanish — same fix, cited source."
5. **(2:30) Lookalike guard.** Ticket `LA03` mentions a missing order but
   its decisive signature is a double charge (RC02). The RC01 fix in memory
   is *not* reused; the trace lists `wrong_reuse_avoided_rcs: [RC01]`.
   "Similar words, different problem — the guard blocks the wrong fix."
6. **(3:00) Benchmark.** Show `results/benchmark.json` comparison:
   accuracy, prompt-token estimate (labelled estimate), steps and time for
   docs-only vs with-memory, split by English repeats, Spanish repeats and
   lookalikes. Read the real numbers from the file; state the simulated-
   reviewer circularity in one sentence.
7. **(3:40) Architecture close.** Datapack diagram: knowledge base +
   learnings → human approval → promoted collective memory → conversations
   and trace artifacts per ticket. "Built on Meko: datapacks, context_search,
   memory promotion, conversations and artifacts — one shared memory for
   every support agent, in every language."

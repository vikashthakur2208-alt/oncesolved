"""Benchmark: docs-only vs with-memory, from actual runs.

Two fresh datapacks. Docs-only never learns. With-memory first runs the
12 English learning tickets through draft -> simulated human approval ->
promote, then solves the 30 test tickets (12 English repeats, 12 Spanish
repeats, 6 lookalikes). Grading checks the answer text for the playbook
key phrases of the true root cause. Token figures are estimates from the
prompt text actually constructed in each run (chars/4, labelled).
"""
from __future__ import annotations
import glob, os, statistics, time
from .agent import OnceSolvedAgent
from .dataset import learning_tickets, test_tickets
from .spec import ROOT_CAUSES

BY_ID = {rc["id"]: rc for rc in ROOT_CAUSES}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def grade(ticket, answer):
    phrases = BY_ID[ticket["root_cause"]]["key_phrases"]
    low = answer.lower()
    hits = [p for p in phrases if p.lower() in low]
    correct = len(hits) == len(phrases)
    partial = (not correct) and len(hits) >= 1
    wrong_rc_reused = False
    return {"key_phrases_hit": hits, "key_phrases_total": len(phrases),
            "correct": correct, "partial": partial,
            "wrong_rc_reused": wrong_rc_reused}


def seed_kb(agent):
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "kb", "*.md"))):
        agent.backend.upload_kb_file(path, agent.datapack_id)


def run_arm(backend, name, use_memory, learn_first, keep_datapack=False):
    dp_id = backend.ensure_datapack(name)
    agent = OnceSolvedAgent(backend, dp_id)
    seed_kb(agent)
    learning_log = []
    if learn_first:
        for t in learning_tickets():
            cand = agent.draft_candidate(t)
            appr = agent.approve(cand["memory_id"], approver="simulated_human_reviewer")
            learning_log.append({"ticket_id": t["id"], "root_cause": cand["root_cause"],
                                 "memory_id": cand["memory_id"], "status": appr["status"]})
    rows = []
    for t in test_tickets():
        started = time.perf_counter()
        trace = agent.solve(t, use_memory=use_memory)
        wall = time.perf_counter() - started
        g = grade(t, trace["answer"])
        wrong = (trace["decision"] == "reuse_memory" and trace["triage_rc"] != t["root_cause"])
        rows.append({
            "ticket_id": t["id"], "kind": t["kind"], "language": t["language"],
            "true_rc": t["root_cause"], "triage_rc": trace["triage_rc"],
            "decision": trace["decision"],
            "correct": g["correct"], "partial": g["partial"],
            "key_phrases_hit": g["key_phrases_hit"],
            "wrong_rc_reused": wrong,
            "prompt_tokens_estimate": trace["prompt_tokens_estimate"],
            "step_count": trace["step_count"], "steps": trace["steps"],
            "elapsed_ms_agent": trace["elapsed_ms"],
            "wall_seconds_run": round(wall, 4),
            "citation": trace.get("citation"),
            "meko_token_savings": trace.get("meko_token_savings"),
            "answer_excerpt": trace["answer"][:300],
        })
    def agg(sub):
        if not sub:
            return {"n": 0}
        return {
            "n": len(sub),
            "correct": sum(r["correct"] for r in sub),
            "partial": sum(r["partial"] for r in sub),
            "accuracy": round(sum(r["correct"] for r in sub) / len(sub), 4),
            "avg_prompt_tokens_estimate": round(statistics.mean(r["prompt_tokens_estimate"] for r in sub), 1),
            "avg_step_count": round(statistics.mean(r["step_count"] for r in sub), 2),
            "avg_elapsed_ms_agent": round(statistics.mean(r["elapsed_ms_agent"] for r in sub), 1),
            "wrong_rc_reused": sum(r["wrong_rc_reused"] for r in sub),
            "escalations": sum(r["decision"] == "escalate" for r in sub),
            "reuse_memory": sum(r["decision"] == "reuse_memory" for r in sub),
        }
    summary = {
        "all": agg(rows),
        "repeat_en": agg([r for r in rows if r["kind"] == "repeat_en"]),
        "repeat_es": agg([r for r in rows if r["kind"] == "repeat_es"]),
        "lookalike": agg([r for r in rows if r["kind"] == "lookalike"]),
    }
    describe = {}
    metrics = {}
    try:
        describe = backend.describe(dp_id)
    except Exception as e:
        describe = {"error": str(e)}
    try:
        metrics = backend.metrics(dp_id)
    except Exception as e:
        metrics = {"error": str(e)}
    result = {"datapack_name": name, "datapack_id": dp_id, "use_memory": use_memory,
              "learning_log": learning_log, "summary": summary, "rows": rows,
              "datapack_describe": describe, "datapack_metrics": metrics}
    if not keep_datapack:
        try:
            backend.delete_datapack(dp_id)
            result["datapack_deleted_after_run"] = True
        except Exception as e:
            result["datapack_delete_error"] = str(e)
    return result


def run_benchmark(backend, stamp=None, keep_datapacks=False):
    stamp = stamp or time.strftime("%Y%m%d%H%M%S")
    docs = run_arm(backend, f"OnceSolved DocsOnly {stamp}", use_memory=False,
                   learn_first=False, keep_datapack=keep_datapacks)
    mem = run_arm(backend, f"OnceSolved WithMemory {stamp}", use_memory=True,
                  learn_first=True, keep_datapack=keep_datapacks)
    def delta(key, sub="all"):
        a = docs["summary"][sub].get(key, 0)
        b = mem["summary"][sub].get(key, 0)
        return {"docs_only": a, "with_memory": b, "difference": round(b - a, 4) if isinstance(a, float) or isinstance(b, float) else b - a}
    return {
        "backend": backend.name,
        "generated_at_local": time.strftime("%Y-%m-%d %H:%M:%S"),
        "methodology": {
            "test_tickets": "30 = 12 English repeats + 12 Spanish repeats + 6 lookalikes",
            "learning_tickets": "12 English first tickets, namespaced RC01-RC12",
            "tokens": "ESTIMATE chars/4 of the prompt text actually constructed per ticket; Meko token_savings (its own estimate) kept per row",
            "time": "agent elapsed_ms measured inside solve(); wall_seconds_run around solve",
            "steps": "pipeline steps executed per ticket",
            "circularity_disclosure": "Learning-phase candidate fixes are drafted from the resolution playbook by a simulated specialist and approved by a simulated reviewer. Test-ticket solving never reads key phrases; grading does. This mirrors a human-approved loop but is simulated in the benchmark.",
        },
        "docs_only": docs, "with_memory": mem,
        "comparison": {
            "accuracy_all": delta("accuracy"),
            "avg_prompt_tokens_estimate_all": delta("avg_prompt_tokens_estimate"),
            "avg_step_count_all": delta("avg_step_count"),
            "avg_elapsed_ms_agent_all": delta("avg_elapsed_ms_agent"),
            "accuracy_repeat_es": delta("accuracy", "repeat_es"),
            "wrong_rc_reused_all": delta("wrong_rc_reused"),
        },
    }

"""CLI: demo, benchmark, serve, learn-one."""
from __future__ import annotations
import argparse, glob, json, os, sys, time
from .agent import OnceSolvedAgent
from .backends import LocalFallbackBackend, MekoBackend
from .benchmark import run_benchmark, seed_kb
from .dataset import all_tickets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_backend(kind):
    if kind == "fallback":
        return LocalFallbackBackend()
    return MekoBackend()


def get_agent(backend, datapack_name, upload=False):
    dp_id = backend.ensure_datapack(datapack_name)
    agent = OnceSolvedAgent(backend, dp_id)
    if upload:
        seed_kb(agent)
    return agent


def cmd_demo(args):
    backend = make_backend(args.backend)
    stamp = time.strftime("%Y%m%d%H%M%S")
    name = args.datapack or f"OnceSolved Demo {stamp}"
    agent = get_agent(backend, name, upload=True)
    by_id = {t["id"]: t for t in all_tickets()}
    out = {"backend": backend.name, "datapack_name": name, "datapack_id": agent.datapack_id, "events": []}
    # 1. Spanish ticket first: no memory yet -> KB solve (proves search-before-solving)
    t_es = by_id["T01-REPEAT-ES"]
    tr = agent.solve(t_es, use_memory=True)
    out["events"].append({"step": "spanish_before_learning", "ticket": t_es["id"], "trace": tr})
    print(f"[1] Spanish ticket before any learning -> decision={tr['decision']} triage={tr['triage_rc']}")
    # 2. English learning ticket -> draft -> human approve -> promote
    t_learn = by_id["T01-LEARN"]
    cand = agent.draft_candidate(t_learn)
    print(f"[2] English learning ticket -> candidate {cand['root_cause']} status={cand['status']}")
    # Before approval, promoted lookup must miss
    before = agent.find_promoted_for("RC01")
    print(f"    promoted RC01 before approval: {before}")
    appr = agent.approve(cand["memory_id"], approver=args.approver)
    print(f"[3] Human approval -> {appr['status']} result={appr['promote_result']}")
    out["events"].append({"step": "learn_approve", "ticket": t_learn["id"], "candidate": cand, "approval": appr,
                          "promoted_before_approval": bool(before)})
    # 4. Same Spanish ticket again -> reuse English-learned fix
    tr2 = agent.solve(t_es, use_memory=True)
    out["events"].append({"step": "spanish_after_learning", "ticket": t_es["id"], "trace": tr2})
    print(f"[4] Same Spanish ticket after approval -> decision={tr2['decision']} citation={tr2.get('citation')}")
    print(f"    answer: {tr2['answer'][:400]}")
    # 5. Lookalike LA03 (true RC02, surface RC01) with only RC01 promoted
    t_la = by_id["LA03"]
    tr3 = agent.solve(t_la, use_memory=True)
    out["events"].append({"step": "lookalike_guard", "ticket": t_la["id"], "true_rc": t_la["root_cause"], "trace": tr3})
    print(f"[5] Lookalike LA03 true=RC02 -> triage={tr3['triage_rc']} decision={tr3['decision']} avoided={tr3.get('wrong_reuse_avoided_rcs')}")
    out["datapack_describe"] = backend.describe(agent.datapack_id)
    try:
        out["datapack_metrics"] = backend.metrics(agent.datapack_id)
    except Exception as e:
        out["datapack_metrics"] = {"error": str(e)}
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=2)
        print(f"demo trace saved: {args.out}")
    return out


def cmd_benchmark(args):
    backend = make_backend(args.backend)
    result = run_benchmark(backend, keep_datapacks=args.keep_datapacks)
    out = args.out or os.path.join(ROOT, "results", "benchmark.json")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(f"benchmark saved: {out}")
    for label in ("docs_only", "with_memory"):
        s = result[label]["summary"]["all"]
        print(label, s)
    print("comparison:", json.dumps(result["comparison"], indent=2))
    return result


def main(argv=None):
    p = argparse.ArgumentParser(prog="oncesolved", description="OnceSolved — never solve the same problem twice")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo"); d.add_argument("--backend", choices=["meko", "fallback"], default="meko")
    d.add_argument("--datapack"); d.add_argument("--approver", default="vikash_kumar_human_reviewer")
    d.add_argument("--out", default=os.path.join(ROOT, "results", "demo_trace.json")); d.set_defaults(fn=cmd_demo)
    b = sub.add_parser("benchmark"); b.add_argument("--backend", choices=["meko", "fallback"], default="meko")
    b.add_argument("--out"); b.add_argument("--keep-datapacks", action="store_true"); b.set_defaults(fn=cmd_benchmark)
    s = sub.add_parser("serve"); s.add_argument("--backend", choices=["meko", "fallback"], default="meko")
    s.add_argument("--datapack", default="OnceSolved Web"); s.add_argument("--port", type=int, default=8765)
    def serve_fn(a):
        from .server import serve
        serve(make_backend(a.backend), a.datapack, a.port)
    s.set_defaults(fn=serve_fn)
    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()

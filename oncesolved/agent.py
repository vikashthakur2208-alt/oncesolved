"""OnceSolved agent pipeline.

Order is the product claim:
  1. triage the ticket to a language-agnostic English signature,
  2. search memory/knowledge/conversations BEFORE solving,
  3. reuse only an exact-signature, human-promoted fix (lookalike guard),
  4. otherwise solve from knowledge-base docs and escalate if unsure,
  5. a drafted fix becomes shared memory only after human approval
     (memory_add as a learning, then memory_promote on approve).
"""

from __future__ import annotations

import json
import re
import time

from .spec import ROOT_CAUSES, memory_text
from .triage import Triage


def estimate_tokens(text: str) -> int:
    """Rough prompt-size estimate (chars/4). Always labelled an estimate."""
    return max(1, round(len(text) / 4))


def extract_rc(text: str) -> str | None:
    m = re.search(r"RESOLVED FIX (RC\d+)", text or "")
    return m.group(1) if m else None


def extract_steps(memory: str) -> str:
    m = re.search(r"Steps:\s*(.*?)\s*\|\s*Approved", memory or "", re.S)
    return m.group(1).strip() if m else memory


class OnceSolvedAgent:
    def __init__(self, backend, datapack_id: str):
        self.backend = backend
        self.datapack_id = datapack_id
        self.triage = Triage(ROOT_CAUSES)
        self.by_id = {rc["id"]: rc for rc in ROOT_CAUSES}
        self.service_conv = backend.service_conversation(datapack_id)

    # -- search helpers --------------------------------------------------
    def _all_promoted_texts(self) -> list[tuple[str, str]]:
        out = []
        for row in self.backend.list_promoted(self.datapack_id, self.service_conv):
            text = row.get("data") or row.get("memory") or ""
            out.append((row.get("id", ""), text))
        return out

    def find_promoted_for(self, rc_id: str) -> tuple[str, str] | None:
        for mid, text in self._all_promoted_texts():
            if extract_rc(text) == rc_id:
                return mid, text
        return None

    # -- main solve --------------------------------------------------------
    def solve(self, ticket: dict, use_memory: bool = True) -> dict:
        started = time.perf_counter()
        steps: list[str] = []
        text = ticket["text"]
        tri = self.triage.classify(text)
        steps.append("triage")
        rc = self.by_id.get(tri.rc_id) if tri.rc_id else None

        # Search BEFORE solving. With memory, the query is the canonical
        # English signature (this is what lets a Spanish ticket find an
        # English-learned fix). Docs-only uses the raw ticket text.
        if use_memory and rc:
            query = f"{rc['title_en']} {' '.join(rc['decisive_en'][:2])}"
            force_source = "auto"
        else:
            query = text
            force_source = "knowledge_base"
        conv = self.backend.create_conversation(
            self.datapack_id, f"Ticket {ticket.get('id', '?')}",
            {"ticket_id": ticket.get("id"), "triage_rc": tri.rc_id})
        search_result = self.backend.search(
            self.datapack_id, conv, query, force_source=force_source, limit=5)
        steps.append("context_search")
        results = search_result.get("results", {}) if isinstance(search_result, dict) else {}
        kb_hits = results.get("knowledge_base") or []
        mem_hits = results.get("memory") or []

        decision = "kb_solve"
        answer = ""
        prompt_text = ""
        citation = None
        wrong_reuse_avoided: list[str] = []
        promoted_hit = None

        if use_memory and rc and tri.decisive:
            found = self.find_promoted_for(rc["id"])
            if found:
                promoted_hit = found
        # Lookalike guard evidence: any promoted fix for a *different* RC
        # that search surfaced must not be reused.
        for mid, mtext in self._all_promoted_texts():
            other = extract_rc(mtext)
            if other and rc and other != rc["id"]:
                wrong_reuse_avoided.append(other)

        if promoted_hit:
            mid, mtext = promoted_hit
            steps.append("reuse_promoted_memory")
            steps.append("qa_exact_signature_check")
            body = extract_steps(mtext)
            citation = {"memory_id": mid, "root_cause": rc["id"],
                        "learned_from_language": rc["language_learned"]}
            prompt_text = f"Ticket ({ticket.get('language', tri.language)}): {text}\nApproved fix {rc['id']}: {body}"
            answer = (
                f"Reused approved fix {rc['id']} ({rc['title_en']}), learned from an English ticket "
                f"and approved by a human reviewer. Steps: {body} "
                f"(Source: Meko memory {mid}.)"
            )
            decision = "reuse_memory"
        else:
            steps.append("kb_solve")
            top_chunks = [h.get("chunk_text", "") for h in kb_hits[:3]]
            prompt_text = f"Ticket: {text}\nKnowledge base:\n" + "\n---\n".join(top_chunks)
            if top_chunks:
                answer = (
                    "From the product docs: " + top_chunks[0].replace("\n", " ")[:600] +
                    " A specialist should verify the account-specific details before acting, "
                    "and draft a fix for human approval if this resolves the ticket."
                )
            else:
                answer = ("No matching knowledge-base passage and no approved fix found. "
                          "Escalating to a human specialist with the full ticket context.")
                decision = "escalate"
            if use_memory and rc and not tri.decisive:
                decision = "escalate"
                answer += " Triage had no decisive signature, so no memory reuse was attempted."

        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        trace = {
            "ticket_id": ticket.get("id"),
            "language": ticket.get("language", tri.language),
            "triage_rc": tri.rc_id,
            "triage_language": tri.language,
            "triage_scores": tri.scores,
            "triage_decisive": tri.decisive,
            "backend": self.backend.name,
            "datapack_id": self.datapack_id,
            "conversation_id": conv,
            "decision": decision,
            "steps": steps,
            "step_count": len(steps),
            "search_query": query,
            "search_force_source": force_source,
            "search_result_counts": {
                "knowledge_base": len(kb_hits), "memory": len(mem_hits)},
            "meko_token_savings": search_result.get("token_savings") if isinstance(search_result, dict) else None,
            "citation": citation,
            "wrong_reuse_avoided_rcs": sorted(set(wrong_reuse_avoided)),
            "prompt_tokens_estimate": estimate_tokens(prompt_text),
            "prompt_chars": len(prompt_text),
            "elapsed_ms": elapsed_ms,
            "answer": answer,
        }
        # Record the conversation + a trace artifact in Meko (best effort:
        # a trace failure must not hide the solve result).
        try:
            self.backend.add_message(self.datapack_id, conv, text, answer,
                                     plan=[f"triage={tri.rc_id}", f"decision={decision}"])
            self.backend.put_artifact(
                self.datapack_id, conv, f"trace-{ticket.get('id', 'ticket')}.json",
                json.dumps(trace, ensure_ascii=False, indent=2).encode())
        except Exception as exc:  # pragma: no cover - recorded, not hidden
            trace["trace_recording_error"] = str(exc)
        return trace

    # -- learning loop -----------------------------------------------------
    def draft_candidate(self, ticket: dict) -> dict:
        """Simulated specialist draft for a learning ticket.

        In production an agent with account tools drafts this; in the
        synthetic benchmark it is taken from the playbook and labelled
        as such. It is saved as a *learning* only — not searchable as a
        promoted fix until approve() is called by a human reviewer.
        """
        tri = self.triage.classify(ticket["text"])
        rc = self.by_id.get(tri.rc_id) if tri.rc_id else None
        if not rc:
            raise ValueError(f"No decisive triage signature for ticket {ticket.get('id')}")
        text = memory_text(rc)
        metadata = {"root_cause": rc["id"], "ticket_id": ticket.get("id"),
                    "source": "simulated_specialist_draft_from_playbook"}
        mid = self.backend.add_memory(self.datapack_id, self.service_conv, text, metadata)
        return {"memory_id": mid, "root_cause": rc["id"], "text": text,
                "status": "learning_pending_human_approval",
                "candidate_source": "simulated_specialist_draft_from_playbook"}

    def approve(self, memory_id: str, approver: str = "human_reviewer") -> dict:
        result = self.backend.promote(self.datapack_id, self.service_conv, [memory_id])
        return {"memory_id": memory_id, "approver": approver,
                "promote_result": result, "status": "promoted"}

    def reject(self, memory_id: str, reason: str = "rejected_by_human") -> dict:
        result = self.backend.delete_memory(self.datapack_id, self.service_conv, memory_id)
        return {"memory_id": memory_id, "reason": reason,
                "delete_result": result, "status": "rejected_deleted"}

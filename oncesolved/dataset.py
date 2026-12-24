"""Synthetic ticket dataset: 42 tickets.

12 root causes x 3 variants (English learning ticket, English repeat,
Spanish repeat) = 36, plus 6 lookalike tickets whose surface words point
at a different root cause than their decisive signature.
"""

from __future__ import annotations

from .spec import LOOKALIKES, ROOT_CAUSES


def all_tickets() -> list[dict]:
    tickets: list[dict] = []
    for rc in ROOT_CAUSES:
        n = int(rc["id"][2:])
        tickets.append({
            "id": f"T{n:02d}-LEARN", "kind": "learn", "root_cause": rc["id"],
            "language": "en", "text": rc["ticket_en_learn"]})
        tickets.append({
            "id": f"T{n:02d}-REPEAT-EN", "kind": "repeat_en", "root_cause": rc["id"],
            "language": "en", "text": rc["ticket_en_repeat"]})
        tickets.append({
            "id": f"T{n:02d}-REPEAT-ES", "kind": "repeat_es", "root_cause": rc["id"],
            "language": "es", "text": rc["ticket_es_repeat"]})
    for la in LOOKALIKES:
        tickets.append({
            "id": la["id"], "kind": "lookalike", "root_cause": la["true_rc"],
            "misleading_rc": la["misleading_rc"], "language": la["language"],
            "text": la["text"]})
    return tickets


def learning_tickets() -> list[dict]:
    return [t for t in all_tickets() if t["kind"] == "learn"]


def test_tickets() -> list[dict]:
    return [t for t in all_tickets() if t["kind"] != "learn"]

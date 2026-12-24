"""Deterministic multilingual triage signature.

Every ticket, in any language, maps to one canonical English root-cause
signature (RC01..RC12). Decisive phrases outweigh surface words, which is
the lookalike guard: mentioning a refund is not enough to reuse the
refund fix unless the decisive signature matches.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.split())


@dataclass
class TriageResult:
    rc_id: str | None
    language: str
    scores: dict[str, int]
    matched: list[str]
    decisive: bool


class Triage:
    def __init__(self, root_causes: list[dict]):
        self.root_causes = root_causes
        for rc in self.root_causes:
            rc["_dec_en"] = [normalize(p) for p in rc["decisive_en"]]
            rc["_dec_es"] = [normalize(p) for p in rc["decisive_es"]]
            rc["_surf_en"] = [normalize(p) for p in rc["surface_en"]]
            rc["_surf_es"] = [normalize(p) for p in rc["surface_es"]]

    def classify(self, text: str) -> TriageResult:
        t = normalize(text)
        scores: dict[str, int] = {}
        matched: list[str] = []
        decisive_hits: dict[str, int] = {}
        lang = {"en": 0, "es": 0}
        for rc in self.root_causes:
            score = 0
            dec = 0
            for phrase in rc["_dec_en"]:
                if phrase in t:
                    score += 3
                    dec += 1
                    lang["en"] += 1
                    matched.append(f"{rc['id']}:en:{phrase}")
            for phrase in rc["_dec_es"]:
                if phrase in t:
                    score += 3
                    dec += 1
                    lang["es"] += 1
                    matched.append(f"{rc['id']}:es:{phrase}")
            for phrase in rc["_surf_en"]:
                if phrase in t:
                    score += 1
                    lang["en"] += 1
            for phrase in rc["_surf_es"]:
                if phrase in t:
                    score += 1
                    lang["es"] += 1
            if score:
                scores[rc["id"]] = score
                decisive_hits[rc["id"]] = dec
        language = "es" if lang["es"] > lang["en"] else "en"
        if not scores:
            return TriageResult(None, language, {}, matched, False)
        best_rc, _best_score = max(scores.items(), key=lambda kv: (kv[1], kv[0]))
        decisive = decisive_hits.get(best_rc, 0) > 0
        return TriageResult(best_rc if decisive else None, language, scores, matched, decisive)

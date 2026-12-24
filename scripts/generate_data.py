"""Regenerate data/cards.json, data/tickets.json and data/kb/*.md from spec.py."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from oncesolved.spec import ROOT_CAUSES, memory_text  # noqa: E402
from oncesolved.dataset import all_tickets  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
os.makedirs(os.path.join(ROOT, "data", "kb"), exist_ok=True)

cards = []
for rc in ROOT_CAUSES:
    cards.append({
        "id": rc["id"], "title_en": rc["title_en"],
        "language_learned": rc["language_learned"],
        "decisive_en": rc["decisive_en"], "decisive_es": rc["decisive_es"],
        "steps": rc["steps"], "key_phrases": rc["key_phrases"],
        "memory_text": memory_text(rc),
    })
    doc = f"# {rc['kb_title']}\n\n{rc['kb_body']}\n"
    with open(os.path.join(ROOT, "data", "kb", f"{rc['id']}.md"), "w", encoding="utf-8") as fh:
        fh.write(doc)

with open(os.path.join(ROOT, "data", "cards.json"), "w", encoding="utf-8") as fh:
    json.dump(cards, fh, ensure_ascii=False, indent=2)
with open(os.path.join(ROOT, "data", "tickets.json"), "w", encoding="utf-8") as fh:
    json.dump(all_tickets(), fh, ensure_ascii=False, indent=2)
print(f"wrote {len(cards)} cards, {len(all_tickets())} tickets, {len(cards)} kb docs")

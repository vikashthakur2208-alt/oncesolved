"""Memory backends.

MekoBackend talks to a real local Meko server (MCP at /mcp + meko-cli for
knowledge uploads). The token is read at runtime from `meko token --json`
or MEKO_TOKEN and is never stored in this repo.

LocalFallbackBackend is a clearly-labelled stand-in used only for fast unit
tests when Meko is unavailable. Every trace records the backend name, so a
fallback run can never be mistaken for Meko evidence.
"""

from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import urllib.request
import uuid

from .triage import normalize


def _parse_result(payload: dict):
    """MCP replies carry the tool result as a JSON string in structuredContent."""
    try:
        inner = payload["result"]["structuredContent"]["result"]
    except Exception:
        try:
            text = payload["result"]["content"][0]["text"]
            return json.loads(text)
        except Exception:
            return payload
    if isinstance(inner, str):
        try:
            return json.loads(inner)
        except Exception:
            return inner
    return inner


class MekoBackend:
    name = "meko"

    def __init__(self, base_url: str = "http://127.0.0.1:7777", token: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.token = token or os.environ.get("MEKO_TOKEN") or self._token_from_cli()
        self.agent_id = "oncesolved"
        self._service_conv: dict[str, str] = {}
        self._datapack_names: dict[str, str] = {}
        self._bootstrap_conv: str | None = None

    def _bootstrap(self) -> str:
        # datapack_list/create require a conversation_id; mint one in the
        # default datapack first (conversation_create needs none).
        if not self._bootstrap_conv:
            conv = self._mcp("conversation_create", {"title": "OnceSolved bootstrap", "agent_id": self.agent_id})
            self._bootstrap_conv = conv["id"]
        return self._bootstrap_conv

    @staticmethod
    def _token_from_cli() -> str:
        out = subprocess.check_output(["meko", "token", "--json"], timeout=30)
        return json.loads(out)["token"]

    # -- low level -----------------------------------------------------
    def _mcp(self, tool: str, arguments: dict):
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": tool, "arguments": arguments}}
        req = urllib.request.Request(
            f"{self.base_url}/mcp", data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {self.token}",
                     "Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read().decode())
        if "error" in payload:
            raise RuntimeError(f"Meko MCP {tool} failed: {payload['error']}")
        parsed = _parse_result(payload)
        if isinstance(parsed, dict) and parsed.get("error"):
            raise RuntimeError(f"Meko MCP {tool} failed: {parsed}")
        return parsed

    def _rest(self, method: str, path: str):
        req = urllib.request.Request(
            f"{self.base_url}/api/v1{path}", method=method,
            headers={"Authorization": f"Bearer {self.token}",
                     "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.loads(resp.read().decode())
        return payload.get("data", payload)

    # -- datapacks -----------------------------------------------------
    def ensure_datapack(self, name: str) -> str:
        listed = self._mcp("datapack_list", {"query": name, "limit": 0, "conversation_id": self._bootstrap()})
        rows = listed if isinstance(listed, list) else listed.get("datapacks", [])
        for row in rows:
            if isinstance(row, dict) and row.get("datapack_name") == name:
                dp_id = row["datapack_id"]
                self._datapack_names[dp_id] = name
                return dp_id
        created = self._mcp("datapack_create", {"name": name, "conversation_id": self._bootstrap()})
        dp_id = created["datapack_id"]
        self._datapack_names[dp_id] = name
        return dp_id

    def service_conversation(self, datapack_id: str) -> str:
        if datapack_id not in self._service_conv:
            conv = self.create_conversation(datapack_id, "OnceSolved service")
            self._service_conv[datapack_id] = conv
        return self._service_conv[datapack_id]

    def delete_datapack(self, datapack_id: str) -> None:
        name = self._datapack_names.get(datapack_id, datapack_id)
        subprocess.run(["meko-cli", "delete_datapack", name, "--force"],
                       check=True, timeout=120, capture_output=True, text=True)

    def describe(self, datapack_id: str) -> dict:
        return self._mcp("datapack_describe", {"datapack_id": datapack_id, "conversation_id": self.service_conversation(datapack_id)})

    def metrics(self, datapack_id: str) -> dict:
        return self._rest("GET", f"/datapacks/{datapack_id}/metrics")

    # -- knowledge -----------------------------------------------------
    def upload_kb_file(self, path: str, datapack_id: str) -> str:
        name = self._datapack_names.get(datapack_id, datapack_id)
        proc = subprocess.run(["meko-cli", "upload", os.path.abspath(path),
                               "--datapack", name],
                              timeout=300, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"meko-cli upload failed: {proc.stdout} {proc.stderr}")
        return proc.stdout.strip()

    # -- conversations ---------------------------------------------------
    def create_conversation(self, datapack_id: str, title: str, metadata: dict | None = None) -> str:
        args = {"datapack_id": datapack_id, "title": title, "agent_id": self.agent_id}
        if metadata:
            args["metadata"] = json.dumps(metadata)
        conv = self._mcp("conversation_create", args)
        return conv["id"]

    def add_message(self, datapack_id: str, conversation_id: str, user: str, assistant: str,
                    plan: list[str] | None = None) -> dict:
        return self._mcp("conversation_add_message", {
            "datapack_id": datapack_id, "conversation_id": conversation_id,
            "agent_id": self.agent_id, "input": user, "output": assistant,
            "plan": plan or []})

    # -- search / memory ---------------------------------------------------
    def search(self, datapack_id: str, conversation_id: str, query: str,
               force_source: str = "auto", limit: int = 5) -> dict:
        return self._mcp("context_search", {
            "datapack_id": datapack_id, "conversation_id": conversation_id,
            "agent_id": self.agent_id, "query": query,
            "force_source": force_source, "limit": limit})

    def add_memory(self, datapack_id: str, conversation_id: str, text: str,
                     metadata: dict | None = None) -> str:
        args = {"datapack_id": datapack_id, "conversation_id": conversation_id,
                "agent_id": self.agent_id, "text": text}
        if metadata:
            args["metadata"] = json.dumps(metadata)
        result = self._mcp("memory_add", args)
        return result["results"][0]["id"]

    def promote(self, datapack_id: str, conversation_id: str, memory_ids: list[str]) -> dict:
        return self._mcp("memory_promote", {
            "datapack_id": datapack_id, "conversation_id": conversation_id,
            "agent_id": self.agent_id, "memory_ids": memory_ids})

    def delete_memory(self, datapack_id: str, conversation_id: str, memory_id: str) -> dict:
        return self._mcp("memory_delete_by_id", {
            "datapack_id": datapack_id, "conversation_id": conversation_id,
            "agent_id": self.agent_id, "memory_id": memory_id})

    def list_promoted(self, datapack_id: str, conversation_id: str) -> list[dict]:
        result = self._mcp("memory_get_all", {
            "datapack_id": datapack_id, "conversation_id": conversation_id,
            "agent_id": self.agent_id, "promoted": True})
        if isinstance(result, dict):
            return result.get("promoted_memories", [])
        return []

    def put_artifact(self, datapack_id: str, conversation_id: str, filename: str,
                     data: bytes, content_type: str = "application/json") -> dict:
        return self._mcp("artifact_put", {
            "datapack_id": datapack_id, "conversation_id": conversation_id,
            "agent_id": self.agent_id, "filename": filename,
            "content_type": content_type,
            "content_base64": base64.b64encode(data).decode()})


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", normalize(text)))


class LocalFallbackBackend:
    """Keyword stand-in with the same shapes. NOT Meko — labelled as such."""

    name = "local_fallback_not_meko"

    def __init__(self):
        self.datapacks: dict[str, dict] = {}

    def _dp(self, datapack_id: str) -> dict:
        return self.datapacks.setdefault(datapack_id, {
            "name": datapack_id, "kb": [], "learnings": {}, "promoted": {},
            "conversations": {}, "artifacts": {}})

    def ensure_datapack(self, name: str) -> str:
        self._dp(name)
        return name

    def service_conversation(self, datapack_id: str) -> str:
        return self.create_conversation(datapack_id, "OnceSolved service (fallback)")

    def delete_datapack(self, datapack_id: str) -> None:
        self.datapacks.pop(datapack_id, None)

    def describe(self, datapack_id: str) -> dict:
        dp = self._dp(datapack_id)
        return {"datapack_id": datapack_id, "datapack_name": dp["name"],
                "memory_count": len(dp["learnings"]),
                "learnings_count": len(dp["learnings"]),
                "collective_memory_count": len(dp["promoted"]),
                "knowledge_chunk_count": len(dp["kb"]),
                "conversation_count": len(dp["conversations"])}

    def metrics(self, datapack_id: str) -> dict:
        return {"datapack_id": datapack_id, "backend": self.name,
                "note": "fallback metrics are local counts, not Meko token_savings"}

    def upload_kb_file(self, path: str, datapack_id: str) -> str:
        dp = self._dp(datapack_id)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        chunks = [c.strip() for c in re.split(r"\n\s*\n", text) if c.strip()]
        for i, chunk in enumerate(chunks):
            dp["kb"].append({"id": f"kb-{uuid.uuid4().hex[:8]}",
                             "chunk_text": chunk, "document_id": os.path.basename(path),
                             "metadata_filters": {}, "score": 1.0})
        return f"fallback indexed {len(chunks)} chunks from {path}"

    def create_conversation(self, datapack_id: str, title: str, metadata: dict | None = None) -> str:
        dp = self._dp(datapack_id)
        cid = uuid.uuid4().hex
        dp["conversations"][cid] = {"title": title, "metadata": metadata or {}, "messages": []}
        return cid

    def add_message(self, datapack_id: str, conversation_id: str, user: str, assistant: str,
                    plan: list[str] | None = None) -> dict:
        dp = self._dp(datapack_id)
        conv = dp["conversations"].setdefault(conversation_id, {"messages": []})
        conv["messages"].append({"input": user, "output": assistant, "plan": plan or []})
        return {"status": "accepted", "conversation_id": conversation_id}

    def _rank(self, items: list[dict], query: str, text_key: str) -> list[dict]:
        q = _tokens(query)
        scored = []
        for item in items:
            overlap = len(q & _tokens(item[text_key]))
            if overlap:
                scored.append({**item, "score": overlap})
        return sorted(scored, key=lambda x: -x["score"])

    def search(self, datapack_id: str, conversation_id: str, query: str,
               force_source: str = "auto", limit: int = 5) -> dict:
        dp = self._dp(datapack_id)
        # Promoted memories are indexed as KB chunks, mirroring Meko.
        kb_items = list(dp["kb"])
        for mid, text in dp["promoted"].items():
            kb_items.append({"id": mid, "chunk_text": text, "document_id": conversation_id,
                             "metadata_filters": {"source": "memory", "memory_id": mid},
                             "score": 1.0})
        mem_items = [{"id": mid, "memory": text, "score": 1.0}
                     for mid, text in dp["learnings"].items()]
        results = {"knowledge_base": [], "memory": [],
                   "conversation": {"hits": [], "thread": []}}
        if force_source in ("auto", "knowledge_base"):
            results["knowledge_base"] = self._rank(kb_items, query, "chunk_text")[:limit]
        if force_source in ("auto", "memory"):
            results["memory"] = self._rank(mem_items, query, "memory")[:limit]
        return {"results": results,
                "token_savings": {"backend": self.name,
                                   "note": "fallback has no Meko token_savings estimate"}}

    def add_memory(self, datapack_id: str, conversation_id: str, text: str,
                     metadata: dict | None = None) -> str:
        dp = self._dp(datapack_id)
        mid = str(uuid.uuid4())
        dp["learnings"][mid] = text
        return mid

    def promote(self, datapack_id: str, conversation_id: str, memory_ids: list[str]) -> dict:
        dp = self._dp(datapack_id)
        inserted = []
        for mid in memory_ids:
            if mid in dp["learnings"]:
                dp["promoted"][mid] = dp["learnings"].pop(mid)
                inserted.append(mid)
        return {"inserted_ids": inserted, "updated_ids": [], "not_found_ids": []}

    def delete_memory(self, datapack_id: str, conversation_id: str, memory_id: str) -> dict:
        dp = self._dp(datapack_id)
        dp["learnings"].pop(memory_id, None)
        return {"message": "deleted in fallback"}

    def list_promoted(self, datapack_id: str, conversation_id: str) -> list[dict]:
        dp = self._dp(datapack_id)
        return [{"id": mid, "data": text} for mid, text in dp["promoted"].items()]

    def put_artifact(self, datapack_id: str, conversation_id: str, filename: str,
                     data: bytes, content_type: str = "application/json") -> dict:
        dp = self._dp(datapack_id)
        aid = uuid.uuid4().hex
        dp["artifacts"][aid] = data
        return {"artifact_id": aid, "filename": filename, "backend": self.name}

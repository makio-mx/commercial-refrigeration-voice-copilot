#!/usr/bin/env python3
"""Upload/sync approved knowledge to the ElevenLabs agent. Never prints the API key."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))

from config import settings  # noqa: E402
from elevenlabs.prompt import load_system_prompt  # noqa: E402

API = "https://api.elevenlabs.io/v1"
EMBEDDING_MODEL = "e5_mistral_7b_instruct"

DOCUMENTS = [
    {
        "name": "Hussmann VRM Official I&O Manual",
        "path": ROOT / "data/knowledge/vendor/hussmann/VRM/Hussmann_VRM_Official_IO_Manual.pdf",
        "official_url": "https://hussmann.com/ns/Installation_Operation_Manual/PN_3034041_IO_VRM_EN.pdf",
        "usage_mode": "auto",
        "index_rag": True,
    },
    {
        "name": "Hussmann VRL-B1A Official I&O Manual",
        "path": ROOT / "data/knowledge/vendor/hussmann/VRL-B1A/Hussmann_VRL-B1A_Official_IO_Manual.pdf",
        "official_url": "https://www.hussmann.com/ns/Installation_Operation_Manual/IO_VRL_120V_3155541_EN.pdf",
        "usage_mode": "auto",
        "index_rag": True,
    },
    {
        "name": "MVP Troubleshooting Playbook",
        "path": ROOT / "data/knowledge/authored/MVP_Troubleshooting_Playbook.md",
        "usage_mode": "prompt",
        "index_rag": False,
    },
    {
        "name": "Safety and Escalation SOP",
        "path": ROOT / "data/knowledge/authored/Safety_and_Escalation_SOP.md",
        "usage_mode": "prompt",
        "index_rag": False,
    },
]


def headers() -> dict[str, str]:
    return {"xi-api-key": settings.elevenlabs_api_key}


def fail(message: str) -> int:
    print(f"ERROR: {message}", file=sys.stderr)
    return 1


def list_kb(client: httpx.Client, types: str | None = None) -> list[dict]:
    documents: list[dict] = []
    cursor = None
    while True:
        params: dict = {"page_size": 100}
        if types:
            params["types"] = types
        if cursor:
            params["cursor"] = cursor
        response = client.get(f"{API}/convai/knowledge-base", headers=headers(), params=params)
        response.raise_for_status()
        payload = response.json()
        documents.extend(payload.get("documents") or [])
        if not payload.get("has_more"):
            break
        cursor = payload.get("next_cursor")
        if not cursor:
            break
    return documents


def locate_or_create_folder(client: httpx.Client, name: str) -> tuple[str, str]:
    for item in list_kb(client, types="folder"):
        if item.get("name") == name and item.get("type") == "folder":
            print(f"folder reused  {item['id']}  {name}")
            return item["id"], "reused"
    response = client.post(
        f"{API}/convai/knowledge-base/folder",
        headers=headers(),
        json={"name": name},
    )
    if response.status_code >= 400:
        raise RuntimeError(f"Create folder failed ({response.status_code}): {response.text[:500]}")
    folder_id = response.json().get("id")
    print(f"folder created {folder_id}  {name}")
    return folder_id, "created"


def locate_or_upload(client: httpx.Client, spec: dict, folder_id: str) -> tuple[str, str]:
    for item in list_kb(client):
        if item.get("name") == spec["name"] and item.get("type") != "folder":
            print(f"document reused  {item['id']}  {spec['name']}")
            return item["id"], "reused"

    url = spec.get("official_url")
    size = spec["path"].stat().st_size if spec["path"].exists() else 0
    if url and size > 8_000_000:
        print(f"uploading via URL (file is {size} bytes)  {spec['name']}")
        response = client.post(
            f"{API}/convai/knowledge-base/url",
            headers={**headers(), "Content-Type": "application/json"},
            json={"url": url, "name": spec["name"], "parent_folder_id": folder_id},
            timeout=180.0,
        )
        if response.status_code < 400:
            document_id = response.json().get("id")
            print(f"document created {document_id}  {spec['name']} (from official URL)")
            return document_id, "created"
        print(f"URL create failed ({response.status_code}); falling back to file upload")

    print(f"uploading file  {spec['name']}  ({size} bytes)")
    suffix = spec["path"].suffix.lower()
    mime = {
        ".pdf": "application/pdf",
        ".md": "text/markdown",
        ".markdown": "text/markdown",
        ".txt": "text/plain",
        ".html": "text/html",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }.get(suffix, "application/octet-stream")
    with spec["path"].open("rb") as handle:
        files = {"file": (spec["path"].name, handle, mime)}
        data = {"name": spec["name"], "parent_folder_id": folder_id}
        response = client.post(
            f"{API}/convai/knowledge-base/file",
            headers=headers(),
            files=files,
            data=data,
            timeout=600.0,
        )
    if response.status_code >= 400:
        raise RuntimeError(
            f"Upload failed for {spec['name']} ({response.status_code}): {response.text[:800]}"
        )
    document_id = response.json().get("id")
    print(f"document created {document_id}  {spec['name']}")
    return document_id, "created"


def compute_rag_index(client: httpx.Client, document_id: str, name: str) -> str:
    status = "unknown"
    for _ in range(24):
        response = client.post(
            f"{API}/convai/knowledge-base/{document_id}/rag-index",
            headers={**headers(), "Content-Type": "application/json"},
            json={"model": EMBEDDING_MODEL},
        )
        if response.status_code >= 400:
            print(f"RAG index warn  {name}: HTTP {response.status_code} {response.text[:300]}")
            return f"http_{response.status_code}"
        payload = response.json()
        status = (payload.get("status") or "").lower()
        print(f"RAG index       {name}: {status}")
        if status in {"succeeded", "failed", "rag_limit_exceeded", "document_too_small", "cannot_index_folder"}:
            return status
        time.sleep(5)
    return status


def attach_to_agent(client: httpx.Client, docs: list[dict]) -> None:
    response = client.get(f"{API}/convai/agents/{settings.elevenlabs_agent_id}", headers=headers())
    response.raise_for_status()
    agent = response.json()
    conversation = agent["conversation_config"]
    prompt = conversation["agent"]["prompt"]
    prompt["prompt"] = load_system_prompt()
    prompt["rag"] = {
        **(prompt.get("rag") or {}),
        "enabled": True,
        "embedding_model": EMBEDDING_MODEL,
        "max_documents_length": 50000,
        "max_retrieved_rag_chunks_count": 20,
    }
    existing = {item.get("id"): item for item in (prompt.get("knowledge_base") or [])}
    knowledge_base = []
    for spec in docs:
        item = dict(existing.get(spec["id"]) or {})
        item.update(
            {
                "id": spec["id"],
                "name": spec["name"],
                "usage_mode": spec["usage_mode"],
                "type": item.get("type") or "file",
            }
        )
        knowledge_base.append(item)
    prompt["knowledge_base"] = knowledge_base
    if prompt.get("tools") and prompt.get("tool_ids"):
        prompt["tool_ids"] = []
    patch = client.patch(
        f"{API}/convai/agents/{settings.elevenlabs_agent_id}",
        headers={**headers(), "Content-Type": "application/json"},
        json={"conversation_config": conversation},
    )
    if patch.status_code >= 400:
        raise RuntimeError(f"Agent update failed ({patch.status_code}): {patch.text[:800]}")
    print("agent updated   RAG enabled, documents attached, system prompt synced")


def main() -> int:
    if not settings.elevenlabs_api_key:
        return fail("ELEVENLABS_API_KEY is missing. Add it to .env and rerun.")
    if not settings.elevenlabs_agent_id:
        return fail("ELEVENLABS_AGENT_ID is missing. Provision the agent first.")

    missing = [spec["path"] for spec in DOCUMENTS if not spec["path"].exists()]
    if missing:
        rel = ", ".join(str(path.relative_to(ROOT)) for path in missing)
        return fail(f"Local manuals missing. Run scripts/download_knowledge_sources.py first: {rel}")

    try:
        with httpx.Client(timeout=httpx.Timeout(300.0, connect=30.0)) as client:
            folder_id, _ = locate_or_create_folder(client, settings.elevenlabs_kb_folder_name)
            attached = []
            for spec in DOCUMENTS:
                document_id, _ = locate_or_upload(client, spec, folder_id)
                rag_status = None
                if spec["index_rag"]:
                    rag_status = compute_rag_index(client, document_id, spec["name"])
                attached.append({**spec, "id": document_id, "rag_status": rag_status})
            attach_to_agent(client, attached)
    except Exception as exc:
        return fail(str(exc))

    print("\nSync summary")
    print(f"  folder_id     {folder_id}")
    print(f"  folder_name   {settings.elevenlabs_kb_folder_name}")
    print(f"  agent_id      {settings.elevenlabs_agent_id}")
    for spec in attached:
        extra = f"  rag={spec['rag_status']}" if spec.get("rag_status") else "  mode=prompt"
        print(f"  {spec['id']}  {spec['name']}{extra}")
    print("\nSafety SOP and playbook use usage_mode=prompt (always in context).")
    print("Vendor manuals use usage_mode=auto + RAG so they are retrieved by model family.")
    print(
        "Free-form Procedures were not created via API in this sync; "
        "add the Safety SOP as a procedure in the ElevenLabs dashboard if desired."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

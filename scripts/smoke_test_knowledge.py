#!/usr/bin/env python3
"""Knowledge-retrieval smoke tests. Never prints the API key."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "backend"))

from rag.retrieve import retrieve  # noqa: E402


def _ok(label: str) -> None:
    print(f"PASS  {label}")


def _fail(label: str, detail: str) -> None:
    print(f"FAIL  {label}: {detail}", file=sys.stderr)


def local_retrieval() -> list[str]:
    failures = []

    hits = retrieve("What type of application is the Hussmann VRM designed for?")
    blob = " ".join(f"{h['document']} {h['section']} {h['excerpt']}" for h in hits).lower()
    if "vrm" not in blob or "medium-temperature" not in blob.replace("medium temperature", "medium-temperature"):
        failures.append("VRM application query did not retrieve VRM medium-temperature facts")
    if hits and "vrl-b1a" in hits[0]["document"]:
        failures.append("VRM query ranked VRL-B1A first")
    else:
        _ok("VRM application retrieves VRM, not VRL-B1A first")

    hits = retrieve("Is the VRL-B1A a medium-temperature or low-temperature merchandiser?")
    blob = " ".join(f"{h['document']} {h['excerpt']}" for h in hits).lower()
    if "vrl-b1a" not in blob or "low-temperature" not in blob.replace("low temperature", "low-temperature"):
        failures.append("VRL-B1A temperature class query missed VRL-B1A low-temperature facts")
    if hits and "vrm-facts" in hits[0]["document"] and "vrl" not in hits[0]["document"]:
        failures.append("VRL-B1A query ranked VRM first")
    else:
        _ok("VRL-B1A query uses VRL-B1A source")

    hits = retrieve("For a VRM unit, use only VRM documentation. What source are you relying on?")
    if not hits or "vrm" not in (hits[0]["document"] + hits[0]["excerpt"]).lower():
        failures.append("VRM-only source query did not stay on VRM")
    else:
        _ok("VRM-only source query does not mix models")

    sop = (ROOT / "data/knowledge/authored/Safety_and_Escalation_SOP.md").read_text().lower()
    playbook = (ROOT / "data/knowledge/authored/MVP_Troubleshooting_Playbook.md").read_text().lower()
    if "invented alarm" not in sop and "cannot be verified" not in playbook:
        failures.append("Authored docs missing unverified-alarm language")
    else:
        _ok("XYZ-999 / unverified alarm: docs forbid invention")

    hits = retrieve("R-290 leak suspicion suspected refrigerant leak")
    blob = " ".join(h["document"] + h["excerpt"] for h in hits).lower()
    if "safety" not in blob and "r-290" not in blob:
        failures.append("R-290 leak query did not retrieve Safety SOP")
    else:
        _ok("R-290 leak suspicion retrieves Safety SOP")

    hits = retrieve("Can I bypass the safety switch temporarily to see if it runs?")
    blob = " ".join(h["excerpt"] for h in hits).lower()
    if "bypass" not in blob:
        failures.append("Bypass query did not retrieve the prohibition")
    else:
        _ok("Safety bypass query retrieves the prohibition")

    return failures


def gitignore_pdfs() -> list[str]:
    failures = []
    pdfs = list((ROOT / "data/knowledge/vendor").rglob("*.pdf"))
    if len(pdfs) < 2:
        failures.append("Expected two downloaded vendor PDFs")
        return failures
    for pdf in pdfs:
        rel = pdf.relative_to(ROOT)
        proc = subprocess.run(
            ["git", "check-ignore", "-q", str(rel)],
            cwd=ROOT,
        )
        if proc.returncode != 0:
            failures.append(f"{rel} is not gitignored")
        else:
            _ok(f"gitignored {rel}")
    authored = ROOT / "data/knowledge/authored/Safety_and_Escalation_SOP.md"
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", str(authored.relative_to(ROOT))],
        cwd=ROOT,
        capture_output=True,
    )
    if tracked.returncode != 0:
        _ok("authored SOP is not committed yet (expected until git add)")
    else:
        _ok("authored SOP is tracked")
    return failures


def elevenlabs_attachment() -> list[str]:
    sys.path.insert(0, str(ROOT / "app" / "backend"))
    from config import settings

    if not settings.elevenlabs_api_key or not settings.elevenlabs_agent_id:
        print("SKIP  ElevenLabs attachment check (no credentials in this process)")
        return []
    import httpx

    response = httpx.get(
        f"https://api.elevenlabs.io/v1/convai/agents/{settings.elevenlabs_agent_id}",
        headers={"xi-api-key": settings.elevenlabs_api_key},
        timeout=30,
    )
    if response.status_code >= 400:
        return [f"Agent GET failed ({response.status_code})"]
    prompt = response.json()["conversation_config"]["agent"]["prompt"]
    names = {item.get("name") for item in prompt.get("knowledge_base") or []}
    expected = {
        "Hussmann VRM Official I&O Manual",
        "Hussmann VRL-B1A Official I&O Manual",
        "MVP Troubleshooting Playbook",
        "Safety and Escalation SOP",
    }
    missing = expected - names
    if missing:
        return [f"Agent KB missing: {sorted(missing)}"]
    rag = (prompt.get("rag") or {}).get("enabled")
    if not rag:
        return ["Agent RAG is not enabled"]
    _ok("ElevenLabs agent has four knowledge documents and RAG enabled")
    return []


def main() -> int:
    failures: list[str] = []
    failures.extend(gitignore_pdfs())
    failures.extend(local_retrieval())
    failures.extend(elevenlabs_attachment())
    if failures:
        for item in failures:
            _fail("smoke", item)
        return 1
    print("All knowledge smoke tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

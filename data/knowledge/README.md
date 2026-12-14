# Knowledge base — Hussmann VRM and VRL-B1A

v1 is two product families, not a generic refrigeration encyclopedia.

## Why only VRM and VRL-B1A

The first grounded MVP needs model isolation we can evaluate:

| Family | Application | Role |
| --- | --- | --- |
| Hussmann VRM | Medium-temperature self-contained reach-in | First MT family |
| Hussmann VRL-B1A | Low-temperature self-contained reach-in | First LT family |

Add more models only after official manuals and isolation evals exist.

## Vendor docs vs authored playbooks

- **Vendor** (`vendor/hussmann/`): official Installation & Operation manuals. Source of truth for specifications, alarms, and service procedures.
- **Authored** (`authored/`): our orchestration playbook and Safety SOP. They do **not** replace manufacturer instructions.

The playbook is a scaffold: collect context, retrieve the right manual, ask one question, escalate rather than guess.

## Why PDFs are not committed

The manuals are Hussmann-owned. We store URLs and checksums in Git. Developers download locally. Do not redistribute the PDFs in this repository or on GitHub.

`.gitignore` excludes `data/knowledge/vendor/**/*.pdf`.

## Download

```bash
python scripts/download_knowledge_sources.py
python scripts/download_knowledge_sources.py --refresh   # force re-download
```

Writes files under `data/knowledge/vendor/hussmann/VRM/` and `.../VRL-B1A/`, plus `download_metadata.json` (checksum, URL, timestamp).

## Sync to ElevenLabs

Requires `ELEVENLABS_API_KEY` and `ELEVENLABS_AGENT_ID` in `.env`.

```bash
python scripts/sync_elevenlabs_knowledge.py
```

Creates/reuses folder `commercial-refrigeration-mvp`, uploads the two manuals plus playbook and Safety SOP, attaches them to the agent, enables RAG on the large manuals, and sets the Safety SOP + playbook to `prompt` (always in context).

## Refresh

1. `python scripts/download_knowledge_sources.py --refresh`
2. Delete the old ElevenLabs documents in the dashboard if checksums changed, **or** rename and re-run sync (sync reuses documents with the same name).
3. `python scripts/sync_elevenlabs_knowledge.py`
4. `python scripts/smoke_test_knowledge.py`

## Verify model-specific retrieval

```bash
python scripts/smoke_test_knowledge.py
python -m pytest tests/test_knowledge.py
```

The agent must identify VRM vs VRL-B1A **before** giving model-specific procedural guidance. A VRM question must not be answered from the VRL-B1A manual.

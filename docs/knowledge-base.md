# Knowledge & grounding

The agent must identify the equipment family before retrieving model-specific procedural guidance.

```text
Technician
   ↓
ElevenLabs Voice Agent
   ↓
Model / asset context
   ↓
Knowledge retrieval
   ├── Hussmann VRM manual
   ├── Hussmann VRL-B1A manual
   ├── Troubleshooting playbook
   └── Safety & escalation SOP
   ↓
Next diagnostic question / escalation
```

## Approved families (v1)

- **Hussmann VRM** — medium-temperature, self-contained, R-290. Official I&O manual is the source of truth.
- **Hussmann VRL-B1A** — low-temperature, self-contained, R-290, hot-gas defrost. Official I&O manual is the source of truth.

Never mix model-specific procedures across families.

## How each document is used

| Document | ElevenLabs usage | Why |
| --- | --- | --- |
| VRM official manual | `auto` + RAG | Large vendor PDF; retrieve only when the case is VRM |
| VRL-B1A official manual | `auto` + RAG | Large vendor PDF; retrieve only when the case is VRL-B1A |
| MVP troubleshooting playbook | `prompt` | Small orchestration scaffold; always available |
| Safety and escalation SOP | `prompt` | Must apply on every turn; safety outranks convenience |

## Operator commands

```bash
python scripts/download_knowledge_sources.py
python scripts/sync_elevenlabs_knowledge.py
python scripts/smoke_test_knowledge.py
```

Details: [`data/knowledge/README.md`](../data/knowledge/README.md). Sources: [`data/knowledge/KNOWLEDGE_SOURCES.md`](../data/knowledge/KNOWLEDGE_SOURCES.md).

# Architecture

## Overview

The MVP is a voice technician console talking to an ElevenLabs Conversational AI agent. The agent calls FastAPI tool webhooks. Tools read deterministic JSON mocks. Safety gates sit in front of every recommendation. A tiny Markdown corpus is the only technical knowledge source.

```mermaid
flowchart TD
  tech[Technician console app/web] -->|mic / speaker WebSocket| el[ElevenLabs ConvAI]
  tech -->|signed URL and session| api[FastAPI]
  el -->|client tool call in the browser| tech
  tech -->|POST /api/tools| api
  api --> safety[Safety gates]
  api --> rag[Approved knowledge]
  api --> tools[Mocked enterprise tools]
  tools --> data[JSON: assets telemetry history parts]
  api --> state[Session diagnostic state]
  state --> tech
```

## Frontend

`app/web` — FastAPI-served HTML/JS technician console. This is the only frontend the demo runs. An early React/Vite stub is archived under `docs/legacy/react-console` and is not part of setup.

Primary screen: work order, site, Hussmann VRM asset, temperature vs setpoint, simulated monitoring alert, technician observation, current step, collected readings, voice state, and actions (start/end, escalate, resolved).

## Backend

`app/backend` — FastAPI.

- `main.py` — HTTP API, CORS, health, tool webhooks, session
- `config.py` — environment
- `models/` — Pydantic schemas
- `tools/` — mocked enterprise adapters
- `rag/` — retrieve approved snippets with source metadata
- `safety/` — hard rules before a procedure is spoken
- `elevenlabs/` — system prompt, tool definitions, signed-URL helper

## ElevenLabs

Voice is a core capability, not TTS decoration.

- Interruptible real-time conversation
- Tool invocation against this backend
- Short troubleshooting turns
- Explicit pronunciation of numbers, units, and model IDs

The repository implements the signed-URL session, client-tool handlers, and the system-prompt text. The live agent's voice, LLM, and workflow graph are configured in the ElevenLabs dashboard and are not reproduced by `scripts/provision_elevenlabs_agent.py`. That script only creates a new starter agent from `app/backend/elevenlabs/agent_config.py`.

## RAG

No vector database in v1. Knowledge is a handful of Markdown files with YAML-like headers (`doc`, `section`, `applies_to`). Retrieval is keyword + failure-mode tagging. Every recommendation that cites procedure must return `source_document` + `section`.

## Tools / mock systems

| System mocked | Tool |
| --- | --- |
| FSM / CMMS | `get_asset`, `get_service_history`, `create_or_update_work_order` |
| Controller / monitoring | `get_controller_status`, `get_temperature_history` |
| Parts warehouse | `check_parts_inventory` |
| Expert desk | `escalate_to_expert` |

## Safety

Code-level refusal for bypass, live control, and refrigerant-handling instructions. Prompt-level rules for one-question-at-a-time diagnosis and escalation on conflict. See `docs/safety.md`.

## Data flow for the main demo

1. UI loads `WO-8841` and displays NorthStar / Hussmann VRM / 9.1°C vs 2.0°C / HIGH_TEMP.
2. Voice session starts; agent calls `get_asset` + `get_controller_status`.
3. Technician reports compressor running, evaporator fans running, heavy ice.
4. RAG returns approved VRM / playbook guidance; agent asks one next safe observation.
5. Optional `check_parts_inventory` against simulated demo stock.
6. `create_or_update_work_order` or `escalate_to_expert`.
7. UI shows updated readings, step, and summary.

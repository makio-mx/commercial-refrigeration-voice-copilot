# Architecture

## Overview

The MVP is a voice technician console talking to an ElevenLabs Conversational AI agent. The agent calls FastAPI tool webhooks. Tools read deterministic JSON mocks. Safety gates sit in front of every recommendation. A tiny Markdown corpus is the only technical knowledge source.

```mermaid
flowchart TD
  tech[Technician console] -->|mic / speaker| el[ElevenLabs ConvAI]
  tech -->|session poll| api[FastAPI]
  el -->|tool webhooks| api
  api --> safety[Safety gates]
  api --> rag[Approved knowledge]
  api --> tools[Mocked enterprise tools]
  tools --> data[JSON: assets telemetry history parts]
  api --> state[Session diagnostic state]
  state --> tech
```

## Frontend

`app/frontend` — Vite, React, TypeScript.

Primary screen is a mobile-first technician console: work order, site, asset, controller, live temperature vs setpoint, active alarm, current step, collected readings, voice state, and actions (start/stop, repeat, pause, correct reading, escalate, resolved).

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

Agent configuration lives in `app/backend/elevenlabs/` so the rest of the app does not depend on vendor types.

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

1. UI loads `WO-8841` and displays NorthStar / CR-400 / 9°C vs 2°C.
2. Voice session starts; agent calls `get_asset` + `get_controller_status`.
3. Technician reports compressor running, 38 PSI suction, heavy ice.
4. RAG returns the icing SOP; agent asks if evaporator fans are running.
5. Branch: fans down → fan/motor/contactor path; fans up → defrost / drain / termination-sensor path.
6. Optional `check_parts_inventory`.
7. `create_or_update_work_order` or `escalate_to_expert`.
8. UI shows updated readings, step, and summary.

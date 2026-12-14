# Implementation Plan

Smallest polished build that proves the product thesis in ~2–3 days. Source of truth: `docs/PROJECT_CONTEXT.md`.

## Stack

| Layer | Choice | Why |
| --- | --- | --- |
| Frontend | Vite + React + TypeScript | Fast, mobile-first technician console; ElevenLabs React SDK |
| Backend | FastAPI + Pydantic | Typed tool contracts, webhook tools, evals in Python (3.9+; 3.11 preferred) |
| Voice | ElevenLabs Conversational AI | Real-time, interruptible, tool-calling voice — not TTS bolted on |
| Knowledge | Hussmann VRM + VRL-B1A official manuals in ElevenLabs RAG; authored playbook/SOP always in prompt |
| Data | Deterministic JSON mocks | Demo reliability over fake enterprise integrations |
| Tests | pytest | Tools, safety gates, eval runner |

ElevenLabs code stays in `app/backend/elevenlabs/` and the frontend voice hook. Everything else is host-agnostic.

## Must-have

- One equipment family: Hussmann VRM (VRL-B1A knowledge secondary)
- Five failure modes, ~18 root causes
- Live (or clearly stubbed) voice session with barge-in
- Grounded knowledge retrieval with source metadata
- Seven mocked tools with typed schemas
- Safety gates + expert escalation package
- Work-order summary write-back
- Technician UI: work order, asset, temps, alarm, step, readings, voice state
- 15 eval cases and a runner
- README + architecture/safety/demo/deployment docs

## Nice-to-have (only if the main demo is already convincing)

- Repeat / pause / correct-reading controls fully wired to the agent
- Manager metrics strip (MTTR, escalation rate) as static demo cards
- Short screen recording of the voice demo
- Spanish technician phrasing in the agent prompt (UI remains bilingual-ready)

## Explicitly out of scope

- Generic HVAC assistant / multi-OEM
- Real controller, BMS, FSM, or ERP integrations
- Production authentication / RBAC
- Autonomous equipment control
- Computer vision
- Predictive maintenance
- Automatic parts purchasing
- Full analytics platform

Parked in `docs/future-work.md`.

## Demo domain

Fictional site, real supported equipment family:

- Customer: **NorthStar Foods**
- Site: **Guadalajara Distribution Center**
- Asset: **Hussmann VRM** (`NSF-GDL-VRM-01`)
- Type: Medium-temperature refrigerated merchandiser, grab-and-go
- Controller: **Electronic controller** (no invented OEM model)
- Refrigerant: **R-290** (from approved Hussmann VRM materials)
- Main work order: **WO-8841** — case at 9.1°C vs 2.0°C, compressor and evaporator fans running, simulated monitoring alert HIGH_TEMP, heavy evaporator icing observed

## Phased build

### Phase 1 — Skeleton (this commit)

Repo layout, env, README, this plan.

### Phase 2 — Demo domain

JSON assets, telemetry, history, parts, curated manuals / alarms / SOPs.

### Phase 3 — Tools

Typed mocked tools + pytest coverage.

### Phase 4 — Agent

System prompt, session state, RAG, safety, escalation, work-order write-back. Text `/api/turn` for evals.

### Phase 5 — ElevenLabs

Conversational AI agent, signed URL, barge-in, tool webhooks, pronunciation of units and model numbers.

### Phase 6 — UI

Technician console bound to session state.

### Phase 7 — Evals

15 cases, document results, fix failures.

### Phase 8 — Portfolio polish

README, screenshots, demo script, cleanup.

## Current status

| Phase | Status |
| --- | --- |
| 1 Skeleton | Done |
| 2 Demo domain | Done |
| 3 Tools + safety + RAG | Done (pytest green, 15/15 fixture evals) |
| 4 Agent turn loop | Next |
| 5 ElevenLabs voice | Next |
| 6 UI live session bind | Shell exists; bind after voice |
| 7–8 Evals polish / portfolio | Partial (cases exist) |

## Next highest-value step after this commit

1. Finish tool tests green.
2. Implement session state + system prompt + RAG retrieval.
3. Wire ElevenLabs agent tools to the FastAPI webhooks.
4. Bind the technician console to live session state.

Do not add a vector database, auth system, or second equipment family until the iced-evaporator demo is reliable.

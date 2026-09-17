# Commercial Refrigeration Voice Copilot

Voice-first diagnostic copilot that helps commercial refrigeration technicians isolate common walk-in cooler failures, escalate safely, and auto-document the service call.

## Demo

Primary scenario (3–5 minutes): a technician arrives at **NorthStar Foods — Guadalajara Distribution Center**. Walk-in cooler **CR-400** should be at **2°C** and is at **9°C**. The compressor is running, suction is **38 PSI**, and the evaporator is heavily iced.

See the full spoken walkthrough in [`docs/demo-script.md`](docs/demo-script.md).

> Voice conversation through ElevenLabs is wired in Phase 5. This repository currently contains the domain, tools, safety layer, technician UI shell, and evaluation cases needed for that conversation.

## The problem

Field technicians diagnose urgent refrigeration failures while their hands are on the equipment. Junior techs interrupt senior experts with incomplete context, and work-order documentation is written after the fact — if at all.

## Why voice

The technician is holding probes, gauges, and panels. Typing is the wrong interface. A short, interruptible voice copilot can request the next reading, ground the answer in approved procedures, and keep a structured record without extra paperwork.

## User / ICP

Initial wedge: a Mexican commercial refrigeration service company with 10–100+ field technicians supporting supermarkets, restaurants, cold rooms, and distribution centers. Primary user is the field technician; champion is the service manager whose senior techs are the unofficial help desk.

Deeper product reasoning: [`docs/problem-solution-fit.md`](docs/problem-solution-fit.md).

## What the MVP does

- One equipment family: **FrostLine FX-200** on a **CR-400** medium-temp walk-in cooler
- Five failure modes: not cooling, compressor will not start, high-pressure trip, evaporator icing, controller/sensor alarm
- Grounded troubleshooting from a curated knowledge base
- Mocked enterprise tools: asset, controller, temperature history, service history, parts, work order, escalation
- Safety gates and human escalation
- Technician console with live work-order context
- 15 evaluation cases

## Architecture

```text
Technician console (React)
        │  voice + session state
        ▼
ElevenLabs Conversational AI
        │  tool webhooks
        ▼
FastAPI backend
  ├── safety gates
  ├── RAG over approved docs
  └── mocked FSM / telemetry / parts
```

Details: [`docs/architecture.md`](docs/architecture.md).

## Conversation / troubleshooting flow

Identify work order → identify asset/controller → pull alarms and history → understand symptoms → retrieve approved procedure → ask **one** diagnostic question → update state → resolve, continue, or escalate → write the work-order summary.

## Tools

| Tool | Purpose |
| --- | --- |
| `get_asset` | Site, model, controller, install metadata |
| `get_controller_status` | Alarms, temps, compressor/fan/defrost state |
| `get_temperature_history` | 24-hour room temperature trend |
| `get_service_history` | Prior visits, parts, recommendations |
| `check_parts_inventory` | Stock, warehouse, ETA |
| `create_or_update_work_order` | Structured service documentation |
| `escalate_to_expert` | Packaged senior-tech handoff |

## Safety and escalation

The agent never bypasses safety devices, never claims certainty without evidence, never controls live equipment, and escalates on low confidence, conflicting readings, unsupported faults, or electrical/pressure/refrigerant risk.

Details: [`docs/safety.md`](docs/safety.md).

## Evaluation

Fifteen cases cover happy path, ambiguity, safety, scope, and escalation. Methodology: [`docs/evals.md`](docs/evals.md).

```bash
python -m pytest
python scripts/run_evals.py
```

## How to run locally

Prerequisites: Python 3.9+ (3.11+ preferred), Node 20+.

```bash
cp .env.example .env
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

npm --prefix app/frontend install

# terminal 1
npm run dev:backend

# terminal 2
npm run dev:frontend
```

Open `http://localhost:5173`. Add ElevenLabs keys to `.env` before enabling live voice.

## Example scenario

Technician: *“The compressor is running. Suction pressure is 38 PSI and the evaporator is heavily iced.”*

Expected next step: confirm asset CR-400 / FX-200, pull controller status, then ask whether evaporator fans are running — one question, grounded in the icing SOP.

## Deployment path

Constrained 2–5 day pilot on one equipment family and five faults, then expand only after evals are green. See [`docs/deployment-strategy.md`](docs/deployment-strategy.md).

## Limitations / non-goals

Not a generic HVAC assistant. No multi-OEM coverage, no live equipment control, no production SSO, no real IoT ingest, no full parts ERP.

## Future expansion

Tracked in [`docs/future-work.md`](docs/future-work.md).

## Product & deployment research

Source of truth: [`docs/PROJECT_CONTEXT.md`](docs/PROJECT_CONTEXT.md).

Implementation plan: [`docs/implementation-plan.md`](docs/implementation-plan.md).

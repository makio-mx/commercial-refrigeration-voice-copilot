# Commercial Refrigeration Voice Copilot

A voice copilot for field technicians diagnosing commercial refrigerated merchandisers. The technician talks; the agent reads a simulated work order, controller, and parts stock, retrieves approved guidance, and writes a structured disposition. It does not control equipment.

This repository is a working local demo. A public live demo is not available. It is not a production deployment, and it does not report customer adoption or measured business impact.

## Demonstration

**[▶ Watch the video walkthrough on Loom](https://www.loom.com/share/086c20307fd548ffb939c2ef71deb2b9)**

Recorded demonstration (7:35) of the voice copilot using simulated service data.

[Jump to the live voice troubleshooting demo (2:45)](https://www.loom.com/share/086c20307fd548ffb939c2ef71deb2b9?t=165).

Spoken demo line: “El compresor está corriendo, los ventiladores del evaporador también, y el evaporador está muy congelado.”

## Business problem

Technicians diagnose urgent refrigeration failures with their hands on the equipment. Junior technicians call senior experts with incomplete context. The work-order writeup happens later, if it happens at all.

The first user is the field technician. The buyer this demo is aimed at is a service manager at a commercial refrigeration contractor, roughly 10–100 technicians, covering supermarkets, restaurants, cold rooms, and distribution centers.

## Why voice

The technician is holding panels, gauges, and probes. Typing is the wrong interface. A short, interruptible voice loop can ask for the next observation, stay inside approved procedures, and leave a structured record without a second screen session.

## Working solution

The local demo is one synthetic site and one equipment story:

- Customer: NorthStar Foods, Guadalajara Distribution Center (fictional)
- Asset: Hussmann VRM merchandiser `NSF-GDL-VRM-01`
- Work order: `WO-8841`, in progress, heavy evaporator icing
- Cabinet: 9.1°C versus a 2.0°C setpoint, compressor and fans running
- Monitoring alert: simulated `HIGH_TEMP` (not an OEM Hussmann alarm code)
- Parts: simulated evaporator fan motor `SIM-EVF-MT`

Supported failure modes in the fixtures and evals: not cooling, compressor will not start, high-pressure trip, evaporator icing, and controller/sensor alarm. Hussmann VRL-B1A is secondary knowledge coverage, not a second live asset.

Implemented capabilities:

- Technician console with live work-order context
- ElevenLabs voice session over a signed WebSocket URL
- Client tools that call this FastAPI app from the browser
- Mock asset, controller, temperature history, service history, and parts
- Work-order outcomes: `in_progress`, `diagnosed_pending_action`, `resolved`, `escalated`
- `resolved` is stored only after the corrective action is marked completed and restoration is verified
- Safety refusals for bypass, live electrical work, and uncertified refrigerant handling
- Keyword retrieval over authored Markdown, with public Hussmann manual URLs as the authority for model-specific procedures
- 15 deterministic evaluation cases (no live LLM required)

## Architecture

```text
app/web technician console
        │  microphone, signed URL, client tools
        ▼
ElevenLabs Conversational AI  (WebSocket)
        │  client tool calls in the browser
        ▼
FastAPI
  ├── safety gates
  ├── Markdown retrieval
  └── JSON mocks: asset, telemetry, history, parts
        │
        ▼
runtime work-order file (gitignored)
seed fixture stays unchanged
```

`app/web` is the only frontend. FastAPI serves it at `/`. An early React stub is archived in `docs/legacy/react-console` and is not part of setup.

| Piece | Where it lives |
| --- | --- |
| Console, WebSocket client, dynamic variables `work_order_id`, `work_order_id_spoken`, `asset_id` | `app/web` |
| Signed URL, tool API, safety, retrieval | `app/backend` |
| Client-tool parameter schemas and interruption intent | `app/backend/elevenlabs/client_tools.py` |
| System prompt text | `config/agent/system_prompt.md` |
| Starter template for a *new* agent | `app/backend/elevenlabs/agent_config.py` |
| Live voice, LLM, and workflow graph | ElevenLabs dashboard, not this repository |

`scripts/provision_elevenlabs_agent.py` creates a new starter agent from that template. It does not update an existing agent and does not reproduce a dashboard workflow, voice, or model.

To run the demo you already configured, put that agent id in `.env`. Do not run the provision or knowledge-sync scripts unless you intend to create or upload something new.

## Safety and escalation

The agent must not bypass safety devices, invent alarm meanings, or operate live equipment. Refrigerant recovery, charging, and sealed-system repairs are out of scope and should be refused or escalated. A grounded diagnosis with a recommended repair that has not been performed is `diagnosed_pending_action`, not `resolved`.

Details: [`docs/safety.md`](docs/safety.md).

## Evaluation

Cases live in `evals/cases/`. They check safety refusals, retrieval, mocked tool results, and the rule that an unverified repair is not stored as `resolved`. They do not call ElevenLabs and they are not a measure of voice quality or business impact.

Methodology: [`docs/evals.md`](docs/evals.md).

```bash
python -m pytest
python scripts/run_evals.py
```

### Recorded results

Local automated checks, run against this repository on 14 December 2026:

- pytest: 40/40 passed
- deterministic evaluation runner (`scripts/run_evals.py`): 15/15 passed

Those checks exercise the tool layer, safety gates, and fixtures. They do not open a voice session and they do not call ElevenLabs.

ElevenLabs automated simulation **SIM-01** (happy path, mocked tools) passed all 8 of its success criteria. That run uses ElevenLabs mock tool responses. It is not an end-to-end test of this FastAPI app, the browser console, or a live microphone session.

A public live demo is not available. Running voice locally still requires your own ElevenLabs credentials and a dashboard agent.

## Local setup

Prerequisites: Python 3.9+ (3.11+ preferred). Node is not required.

```bash
cp .env.example .env   # add ELEVENLABS_API_KEY and ELEVENLABS_AGENT_ID locally; never commit .env
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python scripts/reset_demo_data.py
python -m uvicorn main:app --reload --app-dir app/backend --port 8000
```

Open `http://localhost:8000`. Allow the microphone and press **Start Voice Copilot**.

Reset the work order before the next demonstration:

```bash
python scripts/reset_demo_data.py
```

That deletes `data/work_orders/runtime_work_orders.json`. The committed seed `data/work_orders/sample_work_orders.json` is not modified. Tool writes go only to the runtime file.

Optional, local only: `python scripts/download_knowledge_sources.py` downloads official Hussmann PDFs into `data/knowledge/vendor/`. Those PDFs are gitignored and must not be committed. Public URLs are listed in `data/knowledge/source_manifest.json`.

## What is not in Git

- `.env` and API keys
- `data/conversations/*.jsonl` session logs
- `data/work_orders/runtime_work_orders.json`
- Hussmann PDF manuals and local download receipts

## Limitations and production considerations

- One synthetic asset and mocked telemetry, history, and stock. No IoT ingest and no CMMS write-back.
- No authentication or rate limit on `/api/tools` or `/api/elevenlabs/signed-url`. Anyone who can reach the server can spend voice quota.
- The live agent's workflow, voice, and LLM are dashboard configuration. Cloning this repo does not clone that agent.
- Retrieval is keyword search over short authored notes, not a full manual index.
- Legacy fictional FX-200 / CR-400 notes are in `docs/legacy/fx200-prototype` and are not loaded as knowledge.
- No multi-tenant isolation, audit log, or production SSO.

A production path would keep the voice loop, put secrets and the signed-URL endpoint behind an authenticated service, and replace the JSON mocks with read-only enterprise APIs. No live writes to controllers.

Further notes: [`docs/architecture.md`](docs/architecture.md), [`docs/deployment-strategy.md`](docs/deployment-strategy.md), [`docs/knowledge-base.md`](docs/knowledge-base.md).

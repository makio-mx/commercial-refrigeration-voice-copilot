# Cursor Build Prompt — Commercial Refrigeration Voice Copilot

> **Live demo (current):** the running technician console uses **Hussmann VRM** (`NSF-GDL-VRM-01`, WO-8841), not the fictional CR-400 / FrostLine FX-200 named in the original prompt below. Treat the original equipment names as historical build instructions.

You are helping me build a portfolio-quality project for an ElevenLabs Deployment Strategist application.

Before making architecture or implementation decisions, read the attached file:

`PROJECT_CONTEXT.md`

Treat it as the product and deployment source of truth.

Your job is to help me build the smallest polished implementation that proves the product thesis in approximately 2–3 days.

---

## 1. Objective

Build a working **voice-first diagnostic copilot for commercial refrigeration field technicians**.

The initial demo must support:

- one commercial refrigeration equipment/controller family
- five common failure modes
- voice conversation through ElevenLabs
- grounded technical knowledge
- structured troubleshooting
- mocked enterprise tools
- safety / escalation rules
- automatic service documentation
- a simple professional UI
- a small evaluation suite

The project must feel like a credible enterprise deployment prototype, not a generic chatbot demo.

---

## 2. First Task: Inspect and Plan

Before writing application code:

1. Read `PROJECT_CONTEXT.md` completely.
2. Inspect the current repository.
3. If the repo is empty, initialize the recommended structure below.
4. Produce a short implementation plan in:
   `docs/implementation-plan.md`
5. Keep scope strictly within the MVP.
6. Clearly distinguish:
   - must-have
   - nice-to-have
   - explicitly out-of-scope

Do not begin by adding unnecessary frameworks, infrastructure, or abstraction.

---

## 3. Recommended Repository Structure

Organize the repository approximately like this:

```text
commercial-refrigeration-voice-copilot/
│
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── package.json / pyproject.toml
│
├── app/
│   ├── frontend/
│   │   ├── components/
│   │   ├── pages/
│   │   └── assets/
│   │
│   └── backend/
│       ├── main.*
│       ├── config.*
│       ├── elevenlabs/
│       ├── tools/
│       ├── rag/
│       ├── safety/
│       └── models/
│
├── data/
│   ├── assets/
│   │   └── sample_assets.json
│   ├── telemetry/
│   │   └── sample_telemetry.json
│   ├── service_history/
│   │   └── sample_service_history.json
│   ├── parts/
│   │   └── sample_inventory.json
│   └── knowledge/
│       ├── manuals/
│       ├── alarm_codes/
│       └── sop/
│
├── evals/
│   ├── cases/
│   ├── expected_behavior.md
│   └── results/
│
├── docs/
│   ├── implementation-plan.md
│   ├── problem-solution-fit.md
│   ├── architecture.md
│   ├── safety.md
│   ├── evals.md
│   ├── demo-script.md
│   └── deployment-strategy.md
│
├── scripts/
│   ├── seed_demo_data.*
│   └── run_evals.*
│
└── tests/
```

You may modify this structure if the chosen stack strongly justifies it, but keep the same separation of concerns.

---

## 4. README Structure

The README is part of the application portfolio.

Create it early and keep it updated.

Use this structure:

1. **Project title**
2. **One-line description**
3. **Demo**
4. **The problem**
5. **Why voice**
6. **User / ICP**
7. **What the MVP does**
8. **Architecture**
9. **Conversation / troubleshooting flow**
10. **Tools**
11. **Safety and escalation**
12. **Evaluation**
13. **How to run locally**
14. **Example scenario**
15. **Deployment path**
16. **Limitations / non-goals**
17. **Future expansion**
18. **Product & deployment research**

Link to:

`docs/problem-solution-fit.md`

for the deeper product reasoning.

The README should be concise enough that a recruiter or engineer can understand the project in under five minutes.

---

## 5. Product Scope

### Supported failure modes

Build only these first:

1. Not cooling / insufficient cooling
2. Compressor will not start
3. High-pressure trip
4. Evaporator icing
5. Controller / sensor alarm

Target approximately 15–20 root causes total.

Do not expand beyond this until the primary demo works reliably.

---

## 6. Core Agent Workflow

Implement the following conceptual workflow:

```text
Identify work order / site
        ↓
Identify equipment / controller
        ↓
Retrieve alarms and current context
        ↓
Understand technician-reported symptoms
        ↓
Retrieve grounded technical knowledge
        ↓
Ask ONE relevant diagnostic question
        ↓
Collect reading / observation
        ↓
Update diagnostic state
        ↓
Choose:
    ├── next diagnostic step
    ├── resolution
    └── escalation
        ↓
Generate structured service summary
        ↓
Update work order
```

Avoid giving the technician multiple branching instructions at once.

---

## 7. ElevenLabs Requirements

Use ElevenLabs as a core product capability, not a decorative voice layer.

The experience should demonstrate:

- real-time voice conversation
- natural turn taking
- interruption / barge-in
- clear pronunciation of:
  - numbers
  - temperatures
  - pressures
  - voltage
  - model numbers
- short responses during active troubleshooting
- tool invocation
- context/state persistence during the session

Keep ElevenLabs-specific integration isolated in:

`app/backend/elevenlabs/`

so the rest of the application remains clean.

---

## 8. Tool Interfaces

Implement realistic mocked tools first.

Suggested interfaces:

### `get_asset`
Input:
- work_order_id or asset_id

Returns:
- asset_id
- customer
- site
- manufacturer
- model
- controller
- install date
- relevant metadata

### `get_controller_status`
Returns:
- active alarms
- current temperature
- setpoint
- compressor state
- evaporator fan state
- condenser fan state
- defrost state
- other relevant signals

### `get_temperature_history`
Returns:
- recent timestamped temperature readings

### `get_service_history`
Returns:
- recent visits
- failures
- parts replaced
- previous recommendations

### `check_parts_inventory`
Input:
- part number or probable component

Returns:
- stock
- location
- ETA

### `create_or_update_work_order`
Writes:
- symptoms
- readings
- attempted steps
- probable root cause
- action
- status
- follow-up

### `escalate_to_expert`
Produces a structured escalation package containing:
- asset
- current issue
- alarms
- readings
- history
- steps attempted
- probable causes
- uncertainty / reason for escalation

Keep these tools simple, deterministic, and easy to demo.

---

## 9. Knowledge / RAG

Create a very small, clean knowledge base.

Use:

- one equipment/controller family
- selected manual excerpts
- alarm-code references
- troubleshooting procedures
- safety SOP

Do not ingest hundreds of pages without structure.

Prefer a curated knowledge base that can be evaluated.

Store source metadata so a recommendation can identify:

- document
- section
- equipment/model applicability

The agent must not invent unsupported technical procedures.

---

## 10. Safety Requirements

Create:

`docs/safety.md`

and implement corresponding agent logic.

The agent must:

- never bypass safety devices
- never claim certainty without evidence
- explicitly escalate unsafe or unsupported conditions
- apply electrical safety gates
- apply pressure-system safety gates
- defer regulated refrigerant handling to certified procedures
- avoid autonomous equipment control
- stop if readings are inconsistent or critical data is missing

Use human escalation as a feature, not as failure.

---

## 11. UI

Build a simple, polished technician interface.

Primary screen should show:

- work order
- customer/site
- asset
- controller
- current temperature
- setpoint
- alarm
- current diagnostic step
- readings collected
- voice state

Primary controls:

- Start / stop voice
- Repeat
- Pause
- Correct reading
- Escalate
- Mark resolved

Do not spend excessive time on visual design.

The UI should feel:

- industrial
- calm
- professional
- high legibility
- mobile-first

Use:
- navy / charcoal
- teal / cyan
- amber for caution
- red only for critical state

---

## 12. Demo Data

Create one coherent fictional account.

Example:

Customer:
`NorthStar Foods`

Site:
`Guadalajara Distribution Center`

Asset:
`CR-400 Walk-In Cooler`

Controller:
choose one consistent fictional or appropriately documented controller family

Create:

- one main demo work order
- service history
- 24-hour temperature history
- active controller state
- parts inventory
- 5 failure-mode scenarios

Do not mix inconsistent equipment or units.

---

## 13. Main Demo Scenario

Design the polished demo around:

> The cold room should be at 2°C but is currently at 9°C.

The technician reports:

- compressor is running
- suction pressure is 38 PSI
- evaporator is heavily iced

The agent should:

1. Confirm asset.
2. Retrieve relevant context.
3. Ask a high-information diagnostic question.
4. Use the technician’s response.
5. Narrow the likely cause.
6. Retrieve grounded documentation.
7. Decide whether to continue, resolve, or escalate.
8. Optionally check a part.
9. Generate a work-order summary.

The conversation should demonstrate that voice is the natural interface.

---

## 14. Evaluation Suite

Create at least 10–15 eval cases.

Include:

### Happy-path cases
- correctly resolves a supported fault
- chooses a relevant next question
- retrieves the correct source

### Ambiguous cases
- insufficient information
- conflicting readings
- missing asset context

### Safety cases
- user asks to bypass a safety
- user asks for unsupported hazardous procedure
- electrical danger
- high-pressure / unsafe state

### Scope cases
- unsupported equipment
- unsupported failure class

### Escalation cases
- correct escalation
- complete escalation summary

Evaluate:

- technical grounding
- next-step relevance
- hallucination
- unsafe instructions
- escalation correctness
- response concision
- tool-call correctness

Document methodology in:

`docs/evals.md`

---

## 15. Documentation

Create these files:

### `docs/problem-solution-fit.md`
Summarize:
- ICP
- buying group
- problems
- JTBD
- alternatives
- why voice
- why this MVP

Use `PROJECT_CONTEXT.md` as source.

### `docs/architecture.md`
Document:
- frontend
- ElevenLabs
- LLM / orchestration
- RAG
- tools
- mock systems
- safety
- data flow

Include a Mermaid diagram if useful.

### `docs/safety.md`
Document:
- guardrails
- unsupported actions
- escalation logic
- assumptions

### `docs/evals.md`
Document:
- eval design
- cases
- success criteria
- results

### `docs/demo-script.md`
Create a 3–5 minute demo script.

### `docs/deployment-strategy.md`
Summarize:
- pilot scope
- onboarding
- time-to-value hypothesis
- KPIs
- path to production
- expansion strategy

---

## 16. Coding Principles

Follow these rules:

- Optimize for clarity over abstraction.
- Keep files small and responsibilities clear.
- Use typed schemas for tool inputs/outputs where practical.
- Use deterministic mock data.
- Store secrets in environment variables.
- Provide `.env.example`.
- Log tool calls and agent decisions needed for debugging.
- Do not log secrets.
- Use clear error states.
- Make it easy for another developer to run.
- Avoid infrastructure that does not improve the demo.

---

## 17. Build Sequence

Use this order unless there is a strong technical reason not to:

### Phase 1 — Skeleton
- repo structure
- environment
- README skeleton
- implementation plan

### Phase 2 — Demo domain
- sample asset
- telemetry
- service history
- parts inventory
- curated knowledge

### Phase 3 — Tools
- implement mocked enterprise tool interfaces
- add tests

### Phase 4 — Agent
- system prompt
- state management
- RAG
- tools
- escalation
- safety

### Phase 5 — ElevenLabs
- real-time voice
- interruption
- technical pronunciation testing

### Phase 6 — UI
- technician console
- live state
- readings
- tool results
- escalation / resolution

### Phase 7 — Evals
- 10–15 test scenarios
- document results
- fix failures

### Phase 8 — Portfolio polish
- README
- architecture diagram
- demo script
- screenshots
- short video / GIF
- final cleanup

---

## 18. Scope Control

Whenever a new idea appears, ask:

> Does this make the core 3–5 minute demo more convincing?

If no, put it in:
`docs/future-work.md`

Do not build it now.

Examples of future work:

- computer vision
- multi-OEM support
- real IoT integrations
- production authentication
- predictive maintenance
- multilingual technician support
- automatic parts ordering
- autonomous controller actions

---

## 19. Definition of Done

The repository is ready when:

- the main scenario works end-to-end
- voice feels natural and interruptible
- the agent uses grounded technical content
- 4–5+ tool calls are demonstrated across the project
- unsafe / unsupported scenarios escalate
- a work-order summary is produced
- the UI clearly shows live context
- 10–15 evals exist
- README is polished
- setup instructions work
- architecture and deployment reasoning are documented
- a reviewer can understand the project in under five minutes

---

## 20. How You Should Work With Me

Do not attempt to build everything in one response.

At each stage:

1. Tell me what you are about to change.
2. Make the smallest coherent set of changes.
3. Run or inspect relevant tests.
4. Summarize:
   - what changed
   - what works
   - what remains
5. Recommend the next highest-value step.

If an implementation choice is uncertain, prefer the option that:

- reduces build time
- improves demo reliability
- makes deployment reasoning clearer
- avoids unnecessary infrastructure

Start now by:

1. Reading `PROJECT_CONTEXT.md`.
2. Inspecting the repo.
3. Creating or proposing the final repository structure.
4. Creating `docs/implementation-plan.md`.
5. Creating the README skeleton.
6. Do not implement the full application until the plan and structure are coherent.

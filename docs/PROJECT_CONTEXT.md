# Commercial Refrigeration Voice Copilot
## Project Context & Product/Deployment Brief

**Purpose:** This document is the source-of-truth product context for building a small but credible ElevenLabs voice-agent project for a Deployment Strategist application.

**Working project name:** `Commercial Refrigeration Voice Copilot`

**Primary goal:** Build a voice-first field-service copilot that helps commercial refrigeration technicians diagnose a narrow set of common failures, safely escalate when needed, and automatically document the service interaction.

**Primary constraint:** The first version should be small enough to build and polish in roughly 2–3 days.

---

# 1. Product Thesis

Commercial refrigeration technicians often troubleshoot urgent equipment failures while physically working on the equipment. They may be holding probes, gauges, tools, flashlights, opening panels, reading temperatures or pressures, and simultaneously searching manuals or calling a senior technician.

The product thesis is:

> A voice-first diagnostic copilot can reduce time-to-diagnosis and routine expert escalations by bringing approved technical knowledge, asset context, troubleshooting logic, service history, and workflow actions into a hands-free conversation.

The goal is **not** to replace refrigeration expertise or autonomously control equipment.

The goal is to make expert knowledge available at the exact point of field work and to reserve senior experts for cases that truly need them.

---

# 2. Ideal Customer Profile

## 2.1 Primary ICP

Commercial refrigeration service provider, OEM/distributor service arm, or facilities operator with recurring field-service responsibility.

The strongest initial customer is an organization where refrigeration failures create immediate operational pressure and technicians must diagnose equipment across many sites, models, and failure modes.

### Ideal wedge

A Mexican commercial refrigeration service company with:

- 50–500 employees
- 10–100+ field technicians
- Hundreds to thousands of maintained assets
- Customers such as:
  - supermarkets
  - convenience stores
  - restaurants
  - cold rooms
  - food distribution centers
  - hospitality operators
- Recurring maintenance/service contracts
- Frequent emergency calls
- Multiple equipment/controller families
- Senior technicians who receive repeated support calls from junior technicians

These thresholds are hypotheses to validate, not formal industry boundaries.

## 2.2 Revenue Profile

Target hypothesis:

- Roughly US$5M–US$100M annual revenue, OR
- A meaningful recurring service business line

More important than company revenue:

- Installed-base size
- Emergency-call volume
- Service-contract penetration
- Repeat visits
- Technician utilization
- Expert-support bottlenecks

## 2.3 Geography

### Initial
Mexico, especially large retail, food-processing, hospitality, and logistics corridors.

### Expansion
Latin America, especially markets that share:

- similar refrigeration OEMs
- similar controller families
- similar service practices
- Spanish-language field workflows

## 2.4 Disqualifiers

Avoid prioritizing:

- Residential-only HVAC contractors
- Very small service teams
- Companies with extremely low emergency-service volume
- Single-site operators with a senior refrigeration specialist permanently on-site
- Organizations with no repeatable diagnostic process
- Organizations unwilling to use AI even in advisory mode

---

# 3. Culture & Technographics

## 3.1 Why the organization exists

Keep refrigeration assets operating safely, within required temperature ranges, and with minimal disruption to the customer’s business.

Operational chain:

`Temperature compliance ↑ → Product loss ↓ → Downtime ↓ → Service margin ↑`

## 3.2 Operating values

### Restore service fast
The first useful action matters more than a long explanation.

### Safety and compliance
Electrical, pressure, refrigerant, and equipment procedures must be respected.

### First-time fix
Repeat visits destroy margin and customer confidence.

### Practical expertise
Field knowledge is valued more than abstract theory.

### Accountability
Readings, work performed, parts used, and root cause should be captured.

## 3.3 Risk aversion

**Medium–High**

The company may accept AI for:

- diagnosis support
- knowledge retrieval
- call triage
- documentation
- escalation support

before accepting:

- autonomous control
- unrestricted equipment changes
- safety-critical actions

**Product implication:** Start as a copilot, not an autonomous operator.

## 3.4 Digital maturity

**Medium**

Typical organizations may already use:

- service ticketing / FSM
- spreadsheets
- remote monitoring
- controller portals
- phone / WhatsApp
- ERP / parts systems

But technicians still rely heavily on:

- phone calls
- voice notes
- PDFs
- personal experience
- senior technicians

## 3.5 Typical tech stack

### Equipment controls
- Refrigeration controllers
- Rack controllers
- Compressor controls
- Alarm panels

### Remote monitoring
- Temperature monitoring
- BMS / EMS
- Controller portals
- Energy monitoring

### Service management
- FSM
- CMMS
- ERP service modules
- Dispatch systems
- Spreadsheets

### Knowledge
- OEM manuals
- alarm tables
- wiring diagrams
- SOPs
- internal troubleshooting notes
- senior-technician know-how

### Communication
- Phone
- WhatsApp
- Teams
- Email

### Parts / inventory
- ERP
- warehouse system
- parts catalog

---

# 4. Buying Group

## 4.1 User — Refrigeration Technician

### Wants
- Fast next step
- Hands-free guidance
- Minimal typing
- Confidence in recommendations
- Easy escalation

### Adoption risks
- Generic answers
- Long answers
- Wrong equipment context
- Poor recognition of technical terms or numbers
- Advice that feels unsafe
- A workflow slower than calling a senior technician

---

## 4.2 Champion — Service Manager / Dispatch Manager

### Wants
- Fewer expert escalations
- Lower MTTR
- Higher first-time-fix
- Faster onboarding of junior technicians
- Fewer emergency callbacks
- More consistency across technicians

### Best champion
A manager whose senior technicians are constantly interrupted by junior technicians asking for help.

---

## 4.3 Economic Buyer — Head of Service / Operations / GM

### Wants
- Better service margin
- Higher technician productivity
- Better SLA performance
- More service capacity without proportional headcount growth
- Fewer repeat visits / truck rolls

---

## 4.4 Influencer — Senior Refrigeration Engineer / Technical Director

### Wants
- Correct troubleshooting logic
- Safety
- Control over approved sources
- Clear escalation boundaries

### Required product controls
- Approved knowledge sources
- Playbook editor
- confidence thresholds
- evaluation suite
- unsafe-response review
- escalation rules

---

## 4.5 Gatekeeper — IT / Facilities Systems / Security

### Wants
- Controlled data access
- auditability
- role-based access
- safe integrations
- customer separation
- predictable retention policies

---

## 4.6 External Influencer — Key Account / Facilities Customer

Large retailers, restaurant groups, cold-chain customers, or facility operators may define:

- SLAs
- approved procedures
- documentation requirements
- system-access constraints
- compliance expectations

---

# 5. Core Problems

## Problem 1 — Field diagnosis under pressure

### Who
Field technician

### What
Cannot quickly isolate the cause of:

- not cooling
- insufficient cooling
- compressor not starting
- high-pressure trip
- evaporator icing
- sensor/controller alarms

### When
During an urgent service call.

### Where
Store, restaurant, supermarket, cold room, warehouse, or food facility.

### Why it hurts
Every additional diagnostic step can increase:

- downtime
- customer disruption
- risk of product loss
- truck-roll cost
- technician time

---

## Problem 2 — Senior technicians become the help desk

### Who
Service manager and senior technician

### What
Junior and mid-level technicians call senior experts for recurring issues.

### When
Whenever the technician encounters an unfamiliar symptom, model, or measurement.

### Where
Across a distributed service territory.

### Why it hurts
Expert capacity becomes the bottleneck.

---

## Problem 3 — Escalations start with incomplete context

### Who
Senior technician / technical director

### What
Receives messages such as:

> “The cooler isn’t working.”

without:

- equipment model
- controller
- fault code
- readings
- temperature history
- previous repair history
- steps already attempted

### Why it hurts
The expert must reconstruct the case manually before helping.

---

## Problem 4 — Field quality varies by technician

### Who
Operations leader

### What
Diagnostic quality depends heavily on experience.

### When
As the organization:
- hires
- expands geographically
- takes on new customer accounts
- supports more OEMs

### Why it hurts
Repeat visits and callbacks increase.

---

## Problem 5 — Documentation is incomplete

### Who
Technician / service administrator / manager

### What
Readings, root cause, parts, and actions may be captured poorly after the visit.

### Why it hurts
Future technicians start from zero and management has unreliable service data.

---

# 6. Jobs-to-be-Done

## JTBD 1 — Diagnose

> When a refrigeration system is not cooling correctly, I want to be guided through the next safe and relevant diagnostic step, so I can isolate the cause without waiting for a senior technician.

## JTBD 2 — Interpret

> When I see an alarm code or unusual reading, I want the system to interpret it in the context of the exact equipment and symptoms, so I know what it means operationally.

## JTBD 3 — Contextualize

> When troubleshooting, I want service history, manuals, controller data and previous repairs available in one conversation, so I do not have to jump between systems.

## JTBD 4 — Escalate

> When the case exceeds my confidence or authorization, I want to escalate with all readings, actions and likely causes already summarized, so the expert can help immediately.

## JTBD 5 — Document

> When the repair is complete, I want the work performed, measurements, parts and root cause captured automatically, so I can close the ticket without extra paperwork.

## JTBD 6 — Scale Expertise

> When our technician base grows faster than our senior experts, I want proven troubleshooting knowledge embedded in field workflows, so service quality stays consistent as we scale.

---

# 7. Current Alternatives

## Call / WhatsApp a senior technician

### Why it works
- trusted
- contextual
- interactive

### Weakness
- interrupts experts
- availability varies
- does not scale
- knowledge remains tribal

### Copilot opportunity
Resolve routine diagnostic branches and package escalations.

---

## OEM manuals and controller documentation

### Why it works
- authoritative
- technically detailed

### Weakness
- slow to search in the field
- model/version mismatch
- not conversational
- not connected to the service ticket

### Copilot opportunity
Retrieve the exact relevant procedure and convert it into step-by-step field guidance.

---

## Technician memory / experience

### Why it works
Fast for experienced technicians.

### Weakness
Hard to transfer to junior technicians.

### Copilot opportunity
Turn recurring expert patterns into repeatable workflows.

---

## Remote monitoring / BMS / EMS

### Why it works
Shows alarms, trends, and equipment state.

### Weakness
Often answers:
> “What is happening?”

but not:
> “What should I physically check next?”

### Copilot opportunity
Bridge monitoring and physical field troubleshooting.

---

## Generic AI assistant

### Why it works
Fast and conversational.

### Weakness
- no asset context
- weak grounding
- no service-history integration
- safety risk
- no workflow actions

### Copilot opportunity
Domain-constrained agent with approved knowledge and tools.

---

## FSM / CMMS

### Why it works
Good for dispatch and work-order records.

### Weakness
Primarily administrative rather than diagnostic.

### Copilot opportunity
Make structured documentation a by-product of the troubleshooting conversation.

---

# 8. Ideal Solution

## 8.1 Positioning

A **voice-first diagnostic copilot for commercial refrigeration technicians**.

Not:
- a generic chatbot
- a replacement for senior refrigeration technicians
- an autonomous equipment controller

Instead:
- field decision support
- knowledge retrieval
- structured troubleshooting
- escalation
- documentation

---

# 9. Branding

## Brand role

A calm senior technician in your ear.

## Brand promise

> Get to the next safe diagnostic step faster — before the temperature problem becomes a bigger business problem.

## Language

- Short
- operational
- technician-native
- Spanish-first for Mexico
- preserve OEM terminology when useful
- exact units
- repeat critical values for confirmation
- ask one diagnostic question at a time

## Tone

- calm
- direct
- competent
- safety-aware
- respectful
- never theatrical
- never overly chatty

## Voice

- Neutral Latin American Spanish
- Medium-fast pace
- Clear pronunciation of:
  - numbers
  - units
  - acronyms
  - model numbers
- Highly interruptible
- Short acknowledgements followed by action

## Visual system

### Primary
Navy / charcoal

### Secondary
Cool cyan / teal

### Amber
Caution / degraded operation

### Red
Only for safety-critical or temperature-critical states

### Typography
- Inter
- IBM Plex Sans
- or another highly legible system sans-serif

---

# 10. UX & UI

## 10.1 Primary product flow

`Open work order → Identify equipment → Pull context → Voice diagnosis → Resolve / escalate → Parts / documentation`

## 10.2 UX principles

- One diagnostic action at a time
- Technician can interrupt at any moment
- Current readings remain visible
- Avoid typing during troubleshooting
- Expose source/manual on request
- Fast human escalation
- Do not overload the technician with explanations

## 10.3 Technician UI

Should contain:

- large live voice / push-to-talk state
- customer/site
- asset model
- controller
- current temperature
- active alarm
- current diagnostic step
- readings already collected
- buttons/actions:
  - repeat
  - pause
  - correct reading
  - escalate
  - resolved
- optional photo input as later extension

## 10.4 Manager UI

Should contain:

- active urgent sessions
- escalations
- MTTR
- expert-call rate
- repeat visits
- adoption
- common failure modes
- unresolved cases
- knowledge gaps
- agent evaluation results

---

# 11. Priority Integrations

## P0 — Knowledge

- manuals
- alarm-code tables
- controller documentation
- SOPs

Purpose:
Ground all technical guidance.

## P0 — Work-order context

At minimum:
- customer
- site
- equipment
- model
- previous visits
- assigned technician

Can be mocked for the MVP.

## P1 — Remote monitoring / controller data

Examples:
- temperature
- alarms
- status
- trends

Can be mocked for the MVP.

## P1 — Parts inventory

After probable diagnosis:
- required part
- part number
- availability
- location

Can be mocked.

## P2 — Escalation

- WhatsApp
- phone
- Teams
- email
- or a simulated senior-tech endpoint

---

# 12. MVP Scope

## Build principle

**One equipment family. Five common failure modes. One excellent voice workflow.**

Do not build a generic refrigeration assistant.

## Initial failure modes

1. Unit not cooling / insufficient cooling
2. Compressor will not start
3. High-pressure trip
4. Evaporator icing / frost
5. Controller / sensor alarm

Target approximately 15–20 root causes total.

## Core MVP capabilities

### 1. Voice conversation
Use ElevenLabs conversational voice.

Requirements:
- low-latency
- interruptible
- natural technical conversation
- confirm numbers when ambiguity matters

### 2. Grounded knowledge retrieval
Use approved technical documentation only.

### 3. Guided troubleshooting
The agent should:
- collect symptoms
- request relevant measurements
- eliminate causes
- decide next step
- avoid unsupported guesses

### 4. Asset lookup
Example tool:

`get_asset()`

Returns:
- asset ID
- manufacturer
- model
- controller
- site
- service information

### 5. Controller / monitoring context
Example:

`get_controller_status()`

Returns:
- alarms
- current temperature
- setpoint
- compressor state
- fan state
- defrost state

### 6. Temperature history
Example:

`get_temperature_history()`

### 7. Service history
Example:

`get_service_history()`

### 8. Parts inventory
Example:

`check_parts_inventory()`

### 9. Expert escalation
Example:

`escalate_to_expert()`

Produces:
- problem summary
- asset
- alarms
- measurements
- steps attempted
- probable causes
- reason for escalation

### 10. Work-order update
Example:

`create_or_update_work_order()`

Produces:
- diagnostic summary
- readings
- likely root cause
- action taken
- recommended follow-up

---

# 13. Safety Layer

The MVP must include explicit safety thinking.

## Rules

- Use approved-source-only technical guidance.
- Never instruct the technician to bypass a safety device.
- Include electrical safety gates.
- Include pressure-system safety gates.
- Defer refrigerant handling to certified practices.
- Escalate when:
  - confidence is low
  - readings conflict
  - required data is missing
  - case is outside supported fault set
  - safety-critical condition is detected
- Never autonomously modify live equipment.
- Do not claim certainty when evidence is incomplete.

This safety design should appear in both:
- the code / agent prompt
- the project documentation

---

# 14. Buying-Group Product Attributes

## Technician
Needs:
- speed
- clarity
- voice
- minimal typing
- current step
- readings
- source lookup
- escalation

## Service Manager
Needs:
- MTTR
- expert-call rate
- first-time-fix proxy
- repeat visits
- adoption by technician
- common failures
- unresolved cases

## Operations / Buyer
Needs:
- ROI
- technician productivity
- truck-roll reduction
- SLA trends
- service margin

## Technical Director
Needs:
- knowledge-source control
- troubleshooting playbook control
- confidence rules
- safety rules
- evals
- response-review tooling

## IT / Security
Needs:
- RBAC
- audit logs
- read/write permissions
- customer separation
- data-retention settings

---

# 15. Onboarding & Pilot Design

## Target Time-to-Value

**2–5 days** for a constrained pilot with:

- one equipment family
- five failure modes
- existing documentation
- mocked or simple integrations

This is a design target, not a validated benchmark.

## Pilot sequence

### Step 1 — Baseline
Capture:
- MTTR
- expert-support calls
- repeat visits
- first-time-fix
- common faults

### Step 2 — Scope
Select:
- one equipment family
- five failure patterns

### Step 3 — Configure
Load:
- manuals
- alarm documentation
- SOPs
- safety rules
- example service history

### Step 4 — Validate
Replay historical incidents with a senior technician.

### Step 5 — Pilot
Use with 3–10 technicians.

### Step 6 — Expand
Only after reliability:
- more faults
- more equipment
- real monitoring
- parts systems

## Activation Moment

> A technician resolves a real urgent refrigeration issue — or reaches the correct escalation faster — without first calling a senior technician.

## Target Time-to-ROI Evidence

**1–3 weeks**, depending on service volume.

Design hypothesis only.

---

# 16. Superiority Hypothesis

Do not claim validated performance.

Use these as hypotheses to test.

## Compared with manual / PDF lookup

Potential value:
- voice retrieval
- model-specific context
- next-step guidance

Hypothesis:
- 5–10× lower effort to reach relevant information

Potentially true “10×” experience:
Yes, for retrieval effort.

## Compared with calling senior technician

Potential value:
- immediate routine support
- no expert interruption

Hypothesis:
- 2–5× faster access to routine guidance

Likely 10×?
Not end-to-end.

## Compared with controller / BMS alarm screen

Potential value:
Moves from:
> “What alarm fired?”

to:
> “What should I test next?”

Hypothesis:
- 2–4× better workflow continuity

Position:
Complement, not replacement.

## Compared with generic AI

Potential value:
- grounded sources
- asset context
- safety rules
- workflow actions
- escalation

Could feel 10× more reliable in the specific use case.

## Compared with manual work-order entry

Potential value:
Conversation becomes documentation.

Hypothesis:
- 5–10× lower documentation effort

---

# 17. Stickiness

Stickiness should come from utility, not engagement tricks.

## Technician habit loop

`Urgent service call → Ask copilot → Diagnose faster → Auto-document → Return on next call`

## Manager habit loop

`Review incidents → Discover knowledge gaps → Improve playbooks → Reduce escalations`

## Mechanisms

### Workflow embeddedness
Launch from the work order rather than requiring a separate app ritual.

### Accumulated context
Use:
- service history
- previous readings
- equipment context
- approved resolutions

### Institutional knowledge
Successful resolutions can be reviewed and promoted into approved playbooks.

### Proactive triggers
Urgent alarm or work order can preload the relevant asset context.

### Expansion
After one equipment family:
- additional models
- additional controllers
- additional customers
- broader HVAC/R
- cold-chain applications

---

# 18. Pilot Metrics

Primary:

- MTTR
- expert-support calls / escalations
- first-time-fix proxy
- repeat visits

Secondary:

- technician adoption
- task completion
- abandonment
- unsupported-case rate
- escalation quality
- documentation completeness
- response latency
- unsafe-response rate
- hallucination / unsupported recommendation rate

---

# 19. Demo Story

The demo should be approximately 3–5 minutes.

## Example scenario

A technician arrives at a commercial cold room.

Problem:

> The room should be at 2°C but is at 9°C.

Agent starts with asset/work-order context.

Technician says:

> “The compressor is running. Suction pressure is 38 PSI and the evaporator is heavily iced.”

Agent:

1. Confirms asset/model.
2. Retrieves equipment/controller context.
3. Retrieves relevant approved documentation.
4. Asks whether evaporator fans are operating.
5. Technician answers.
6. Agent asks next relevant measurement.
7. Agent narrows likely causes.
8. Agent decides whether:
   - resolve
   - recommend next action
   - escalate
9. Agent updates the work order.
10. If a part is likely needed, agent checks inventory.
11. Final summary is generated.

## Desired demo impression

The reviewer should see:

- voice as a necessary interface
- domain grounding
- tool use
- state/context
- safe decision boundaries
- enterprise integrations
- human escalation
- structured documentation
- measurable business value

---

# 20. Project Positioning for ElevenLabs

This is not intended to communicate:

> “I made a refrigeration chatbot.”

It should communicate:

> “I identified a voice-native enterprise workflow, scoped an initial deployment around a real operational bottleneck, designed the safety and integration model, built the agent, and created a path from prototype to measurable pilot.”

The project should demonstrate both:

## Builder capability
- ElevenLabs
- agent orchestration
- APIs / tools
- RAG
- code
- deployment
- evals

## Deployment Strategist capability
- ICP definition
- user workflow
- problem framing
- business case
- scope control
- stakeholder mapping
- onboarding
- pilot design
- adoption
- measurement
- expansion strategy

---

# 21. Non-Goals for the First Build

Do not build:

- A generic HVAC assistant
- Multi-OEM support
- Full production authentication
- Real equipment control
- A complex analytics platform
- Computer vision unless the core MVP is already excellent
- Real-time IoT infrastructure from scratch
- Perfect enterprise integrations
- A complete parts ERP
- Dozens of failure types

The goal is **depth over breadth**.

---

# 22. Definition of Done

The MVP is ready to publish when:

- A user can run the main demo scenario end-to-end.
- Voice interaction is stable and interruptible.
- The agent uses grounded knowledge.
- At least 4–5 tools are demonstrated.
- Unsafe / unsupported scenarios escalate.
- A service summary is generated.
- A simple UI clearly displays current context.
- The README explains problem, architecture, setup, demo, evals and deployment strategy.
- There is a short demo video or GIF.
- At least 10–15 eval cases exist.
- The repo can be understood by a technical reviewer in under 5 minutes.

---

# 23. Suggested Repository Name

Preferred:

`commercial-refrigeration-voice-copilot`

Alternatives:

- `field-service-voice-copilot`
- `refrigeration-ai-copilot`
- `voice-field-service-agent`

Use the specific name unless there is a strong reason to make the repository broader.

# Problem / Solution Fit

Summarized from `docs/PROJECT_CONTEXT.md` for reviewers. Hypotheses, not validated claims.

## ICP

Mexican commercial refrigeration service company (or OEM/distributor service arm) with:

- 10–100+ field technicians
- Recurring supermarket, restaurant, cold-room, and distribution-center contracts
- Emergency-call volume that interrupts senior technicians

Disqualifiers: residential-only HVAC, tiny teams, no repeatable diagnostic process, refusal to use advisory AI.

## Buying group

| Role | Need from this MVP |
| --- | --- |
| Technician | Fast next step, hands-free, easy escalate |
| Service manager | Fewer expert interruptions, more consistent first-time diagnosis |
| Head of service | Margin, SLA, capacity without headcount |
| Technical director | Approved sources, safety, playbook control |
| IT / security | Auditability later; mock integrations now |

## Problems

1. Diagnosis under pressure at the asset.
2. Senior techs become the help desk.
3. Escalations arrive with “the cooler isn’t working.”
4. Quality varies by technician experience.
5. Documentation is incomplete after the visit.

## Jobs-to-be-done (MVP)

- Diagnose the next safe step.
- Interpret an alarm in asset context.
- Escalate with a complete package.
- Document the visit as a by-product of the conversation.

Contextualize-across-systems and scale-expertise are directionally true but only mocked here.

## Alternatives

Calling a senior tech is trusted but does not scale. OEM PDFs are authoritative but unusable with gloves on. Generic AI is fluent and ungrounded. FSM tools file tickets; they do not tell the tech what to measure next.

## Why voice

The job happens while the technician’s hands are occupied. Voice is the interface that matches the work, not a novelty layer.

## Why this MVP

One controller family, five faults, mocked tools, and a safety-aware conversation is enough to show a Deployment Strategist can scope a real bottleneck, constrain the first deployment, and still ship a working agent.

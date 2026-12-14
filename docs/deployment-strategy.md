# Deployment Strategy

Hypotheses for a first pilot. Not claimed results.

## Pilot scope

- One customer site pattern: distribution-center grab-and-go merchandiser
- One equipment family: Hussmann VRM (VRL-B1A secondary)
- Five failure modes
- 3–10 technicians
- Mocked or CSV-fed work orders and telemetry at first

## Onboarding (target 2–5 days)

1. Baseline: MTTR, expert-call count, repeat visits, top faults.
2. Load approved manuals, alarm table, SOPs, safety rules.
3. Map one work-order template into `get_asset` / history fields.
4. Replay 10 historical tickets with a senior tech (eval suite).
5. Ride-along with three technicians on the iced-evaporator and high-pressure paths.

## Time-to-value hypothesis

A technician resolves a supported urgent fault — or escalates with a complete package — without first calling a senior tech. Designed for the first week of a constrained pilot.

## KPIs

Primary: MTTR, expert-support calls, first-time-fix proxy, repeat visits.  
Secondary: adoption, abandonment, unsupported-case rate, escalation completeness, unsafe-response rate, latency.

## Path to production

| Stage | Integration |
| --- | --- |
| Pilot | JSON / CSV mocks, ElevenLabs agent, this UI |
| Production-thin | Read-only FSM + controller portal pull, WhatsApp/phone escalate |
| Production | RBAC, audit logs, customer separation, retention, parts availability live |

No live writes to controllers.

## Expansion

Only after evals stay green: more VRM faults → VRL-B1A live cases → additional families → real monitoring. Spanish-first field language is an early expansion, not a blocker for the English portfolio demo.

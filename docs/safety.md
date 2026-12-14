# Safety

The copilot is advisory. It does not operate equipment.

## Hard rules

Implemented in `app/backend/safety/` and restated in the agent prompt.

1. Use approved-source technical guidance only. If the corpus has no procedure, say so and escalate.
2. Never instruct anyone to bypass, jumper, or defeat a safety device (HP/LP switches, overloads, door interlocks, pressure relief).
3. Never instruct live electrical work without LOTO / qualified-person language. If voltage is requested, require power isolated and verified dead unless the reading is a designed test point by a qualified technician.
4. Treat pressurized refrigerant circuits as hazardous. Do not give recovery, charging, or brazing steps. Defer to certified refrigerant handling.
5. Never claim certainty when evidence is incomplete.
6. Never autonomously modify setpoints, defrost schedules, or outputs on live equipment.
7. Stop and escalate when readings conflict, required data is missing, the fault is outside the supported set, or a safety-critical condition is present.

## Electrical gates

Trigger phrases / conditions: live voltage on a compressor terminal while panels are open, “jumper the overload”, “bypass the contactor”, exposed wiring, water + electrical.

Response: stop diagnostic advice, require isolation, escalate.

## Pressure-system gates

Trigger: “bypass the high-pressure switch”, “defeat the LP control”, suspected overcharge with unsafe discharge, unknown refrigerant, icing plus proposed torch work.

Response: refuse, explain the risk in one sentence, escalate.

## Refrigerant handling

The agent may ask whether a certified technician will perform leak checks or recovery. It must not walk an uncertified person through charging, venting, or recovery.

## Escalation is a feature

Escalate with a complete package when:

- Confidence is low
- Readings conflict (example: compressor reported running, controller shows compressor off)
- Asset/model is unknown or unsupported
- Failure class is outside the five MVP modes
- Safety-critical condition detected
- User requests an unsafe action

## Assumptions

- Demo equipment is a medium-temp Hussmann VRM merchandiser (R-290), not a CO₂ rack or ammonia system.
- The technician is a trained refrigeration tech, not the public.
- Mock telemetry can be wrong relative to spoken reports; conflict → escalate, do not average the values away.

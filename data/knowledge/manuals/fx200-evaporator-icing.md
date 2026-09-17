---
doc: frostline-fx200-field-manual
section: 4.2 evaporator icing
applies_to: [FrostLine FX-200, CR-400]
failure_modes: [evaporator_icing, not_cooling]
---

# FrostLine FX-200 — Evaporator icing (approved excerpt)

Use this procedure when the coil is iced or alarm A14 is active. Ask one question at a time.

## Why ice stops cooling

Ice insulates the coil. Room air stays warm even if the compressor is running. Suction pressure often falls because the coil cannot absorb heat.

## First split (highest information)

Observe evaporator fans **while calling for cooling** and not in defrost:

- **Fans not running** → treat as airflow failure (motor, contactor, door interlock, fan delay, wiring). Do not keep the compressor running on a fully iced coil longer than needed to confirm the observation.
- **Fans running, coil iced** → treat as defrost effectiveness (heater, termination sensor, drain, duration, too-frequent door openings).

## Measurements that matter

1. Fan run proof (visual / amp draw on fan circuit, isolated per site LOTO rules).
2. Coil sensor vs cabinet air. Large spread with ice supports restricted airflow or failed defrost.
3. Last successful defrost timestamp on FX-200 status screen.
4. Drain pan: standing water or ice in the drain.

## Do not

- Chip ice with tools that can puncture the coil.
- Disable defrost or jumper defrost termination.
- Add refrigerant because suction is low on an iced coil. Ice can mimic undercharge.

## Likely causes in this family

- Failed evaporator fan motor or contactor
- Defrost heater open
- Defrost termination sensor failed closed/open
- Blocked condensate drain
- Excessive infiltration (door)

Escalate if fans, defrost state, and pressures cannot be reconciled.

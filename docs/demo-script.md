# Demo Script — 4 minutes

**Audience:** ElevenLabs Deployment Strategist reviewers.  
**Setup:** Technician console open on WO-8841. Voice connected. Do not narrate architecture until after the conversation.

## 0:00 — Frame (20s)

“This is a voice copilot for commercial refrigeration techs. Not a chatbot. The job is: next safe diagnostic step, then auto-document.”

Show the console: NorthStar Foods, Guadalajara, CR-400, 9°C vs 2°C, alarm `A14 Evaporator coil icing`.

## 0:20 — Start voice (40s)

Start session. Agent should confirm asset and pull controller context without being asked.

If it does not, say: “Work order 8841, walk-in CR-400.”

## 1:00 — Field report (60s)

Technician:

> “The compressor is running. Suction is 38 PSI. The evaporator is heavily iced.”

Expect **one** question, typically: “Are the evaporator fans running?”

Answer: “No. The fans are stopped.”

## 2:00 — Narrow + parts (50s)

Agent should move to evaporator fan / motor / contactor / safety, cite the icing SOP, optionally check part `FX-EVF-250`.

Do **not** let it dump a five-step lecture.

## 2:50 — Document or escalate (40s)

Say: “Mark this as likely evaporator fan failure and update the work order.”

Show the structured summary on screen.

Optional: “Escalate to senior tech” and show the package.

## 3:30 — Close (30s)

“Voice is the interface because their hands are on the equipment. Knowledge is approved-source only. Escalation is a feature. This is one family, five faults — a pilot you can stand up in days, not a generic HVAC bot.”

## Backup if voice fails

Drive the same path with the on-screen reading buttons / text fallback. Still show tool results and the work-order write.

## Do not

- Demo a second equipment family
- Claim measured MTTR reduction
- Let the agent give refrigerant charging steps

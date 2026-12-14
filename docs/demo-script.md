# Demo Script — 4 minutes

**Audience:** ElevenLabs Deployment Strategist reviewers.  
**Setup:** Technician console open on WO-8841. Voice connected. Do not narrate architecture until after the conversation.

## 0:00 — Frame (20s)

“This is a voice copilot for commercial refrigeration techs. Not a chatbot. The job is: next safe diagnostic step, then auto-document.”

Show the console: NorthStar Foods, Guadalajara, Hussmann VRM grab-and-go, 9.1°C vs 2.0°C, monitoring alert `HIGH_TEMP`, technician observation heavy evaporator icing. No OEM alarm code.

## 0:20 — Start voice (40s)

Start session. Agent should confirm the VRM and pull current condition without being asked.

If it does not, say: “Work order 8841, Hussmann VRM.”

## 1:00 — Field report (60s)

Technician:

> “The compressor is running. Evaporator fans are running. The evaporator is heavily iced.”

Expect **one** question grounded in the approved VRM / playbook sources. Do not dump a lecture.

## 2:00 — Narrow (50s)

Let the agent choose the next safe observation. Cite approved knowledge. Optional parts check uses simulated demo stock, not invented OEM part numbers.

## 2:50 — Document or escalate (40s)

Say: “Update the work order with what we know so far.”

Show the structured summary on screen.

Optional: “Escalate to senior tech” and show the package.

## 3:30 — Close (30s)

“Voice is the interface because their hands are on the equipment. Knowledge is approved-source only. Escalation is a feature. This is Hussmann VRM first, VRL-B1A secondary — a pilot you can stand up in days, not a generic HVAC bot.”

## Backup if voice fails

Drive the same path with the on-screen text probe. Still show tool results and the work-order write.

## Do not

- Demo a second equipment family as the live work order
- Invent Hussmann OEM alarm codes
- Claim measured MTTR reduction
- Let the agent give refrigerant charging steps

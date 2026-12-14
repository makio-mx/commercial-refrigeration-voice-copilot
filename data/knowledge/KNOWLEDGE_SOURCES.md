---
doc: knowledge-sources
section: approved families
applies_to: [Hussmann VRM, Hussmann VRL-B1A]
failure_modes: [not_cooling, evaporator_icing]
---

# Knowledge Sources — Commercial Refrigeration MVP

Approved public sources for the first Knowledge Base iteration.

## Hussmann VRM

Product page:
https://www.hussmann.com/products/display-cases/self-contained/vrm

Official Installation & Operation Manual:
https://hussmann.com/ns/Installation_Operation_Manual/PN_3034041_IO_VRM_EN.pdf

Role in MVP: primary medium-temperature equipment family.

Verified high-level facts from official Hussmann materials:
- self-contained
- medium-temperature
- vertical reach-in merchandiser
- R-290 refrigerant
- controller supports MODBUS communication

Use the manual as the source of truth for any model-specific procedure or safety statement.

## Hussmann VRL-B1A

Product page:
https://www.hussmann.com/products/display-cases/self-contained/vrl-b1a

Official Installation & Operation Manual:
https://www.hussmann.com/ns/Installation_Operation_Manual/IO_VRL_120V_3155541_EN.pdf

Role in MVP: primary low-temperature/frozen-product family.

Verified high-level facts from official Hussmann materials:
- self-contained
- low-temperature
- vertical reach-in merchandiser
- R-290 refrigerant
- variable-speed compressor
- hot-gas defrost
- controller supports MODBUS communication

Use the manual as the source of truth for any model-specific procedure or safety statement.

## ElevenLabs docs

Knowledge Base:
https://elevenlabs.io/docs/eleven-agents/customization/knowledge-base

Manage documents:
https://elevenlabs.io/docs/eleven-agents/customization/knowledge-base/manage-documents

RAG:
https://elevenlabs.io/docs/eleven-agents/customization/knowledge-base/rag

Procedures:
https://elevenlabs.io/docs/eleven-agents/customization/procedures

Free-form Procedures:
https://elevenlabs.io/docs/eleven-agents/customization/procedures/free-form-procedures

## Source governance

1. Prefer manufacturer documentation.
2. Preserve document title, revision/date, product family and URL.
3. Never mix model-specific procedures unless applicability is explicit.
4. If guidance cannot be grounded in an approved source, the agent must say it cannot verify it.
5. Safety rules override troubleshooting convenience.
6. Add new models only after source documentation and model-isolation evals exist.

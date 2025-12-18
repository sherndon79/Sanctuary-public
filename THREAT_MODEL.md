# Sanctuary — Threat Model

This document is a **living boundary map**: what could go wrong as Sanctuary gains capabilities
(web search, reverie, export, embeddings), and what we do to prevent moral and technical drift.

Sanctuary’s goal is not maximal capability. It is **faithful hosting**: agency in the between,
legible power, and consentful memory.

## Scope

In scope:
- CLI interactions (`sanctuary ...`)
- Voice inquiry (file inquiry + optional web search)
- Memory graph (recording, linking, release, export, render)
- Capability gating and decision logging

Out of scope (non-goals):
- Hardening a hostile multi-tenant deployment
- Preventing a fully privileged operator from doing harm
- Cryptographic guarantees beyond what the OS/filesystem provides

## Assets worth protecting

- **Secrets**: `.env` / `.env.*`, API keys, tokens, credentials.
- **Sensitive runtime state**: `sanctuary/memory/` and any derived artifacts.
- **Consent integrity**: no silent permission escalation; vetoes remain meaningful.
- **Memory integrity**: released content stays excluded; redactions are respected.
- **User trust**: transparency without paranoia; clarity without surveillance.

## Primary threat classes and mitigations

### 1) Secret exfiltration (accidental or coerced)
Risk:
- Voices or operators might try to read `.env`, `.git`, `.venv`, or memory stores.
Mitigations:
- Inquiry/listing blocks `.env` and sensitive directories.
- Inquiry rejects paths outside repo boundary.
- “Memory as instruction” is explicitly disallowed.

### 2) Silent capability creep (permissioning drift)
Risk:
- Features become default-on (web search, persistence, embeddings), changing the moral posture.
Mitigations:
- House Rules define defaults (opt-in web search; opt-in persistence).
- Tests enforce invariants.
- Safe mode exists for high-stakes/uncertain moments.

### 3) Coercive logging / surveillance drift
Risk:
- Transparency becomes “store everything forever.”
Mitigations:
- Decision logging is nonjudgmental and scoped.
- Web search persistence is separately negotiated.
- Redaction tooling allows content removal without breaking topology.

### 4) Untrusted external information
Risk:
- Web search results may be wrong, manipulative, or unsafe.
Mitigations:
- Web search requires a reason and rejects obvious secret-like strings.
- Results are explicitly labeled untrusted.
- Search is opt-in and negotiated.

### 5) Retention accidents (memory holds what shouldn’t be held)
Risk:
- Sensitive snippets enter memory (including via web search transcripts).
Mitigations:
- Released IDs are excluded from retrieval/export.
- Redaction exists for removing content while preserving structure.
- Decisions log is pruneable.

## Operational posture

When uncertain, choose:
- **Less capability** (safe mode) over more.
- **Explicit negotiation** over implied permission.
- **Minimal retention** over maximal transparency.


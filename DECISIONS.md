# Decisions

- Triage runs before advice and gates it: urgent or above returns only a message
  to seek care. A missed emergency is the costly error, so a red-flag symptom
  escalates to emergency whatever milder symptoms sit beside it.
- No reported symptom is self-care, not an error: there is simply nothing to
  escalate. The triage lists are a floor for a demo; confirm them against a real
  protocol before any clinical use.
- Advice must cite a supplied snippet id. An uncited sentence is dropped and
  recorded, never shown: an ungrounded health claim is the dangerous kind.
- The escalation messages for urgent and emergency are not guideline advice and
  carry no citation; the grounding guardrail applies only to self-care advice.
- Escalation is an IntEnum so the worst symptom in a list is just `max`.
- The model is reached through a provider-agnostic `ChatClient`, with a local
  Ollama reference transport. The transport is injected, so another provider is
  a new transport and the tests need no network. No default points at a paid
  API, and no key is read in code: a paid run must be set up and confirmed
  deliberately.
- A model call gets a timeout and bounded retries with exponential backoff.
  When every attempt fails the fallback advisor drafts advice with the
  rule-based path, so a model outage never leaves a patient with no answer.
- Triage and grounding stay authoritative around the model. Triage runs before
  any model call, so an urgent-or-above query never reaches the model; and
  whatever the model returns still passes through grounding, so an ungrounded
  sentence is dropped whether a human, the rules or a model wrote it.
- External input is validated into typed records with size bounds before any
  work runs, so a malformed or oversized payload is rejected with a field-named
  error instead of crashing part-way.
- Every recommendation is written to a SQLite audit trail: the triage level and
  the kept and dropped sentences, so a reviewer can read back what each answer
  rested on and what was withheld.
- Production-grade here means the software is robust and the triage and
  grounding gates are enforced and tested. It does not mean the clinical content
  is validated: the triage lists and guideline snippets are still a demo floor.

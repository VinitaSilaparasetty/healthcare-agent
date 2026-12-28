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

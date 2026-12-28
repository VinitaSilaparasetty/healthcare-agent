# Health guidance agent

An agentic assistant for personal health questions, built so the two ways it
could do harm are closed off. It triages reported symptoms before anything else,
and it only returns advice that cites a supplied clinical guideline.

## Why
Two failures matter here: missing an emergency, and giving confident advice with
nothing behind it. So triage runs first, and a red-flag symptom escalates to
emergency whatever else is reported. Advice that does not cite a guideline
snippet is dropped, not shown. Every answer carries a clinician-confirmation
disclaimer.

## How it works
1. Triage: map the symptoms to self-care, routine, urgent or emergency. Urgent or
   above stops here, because the only safe output is to seek care.
2. Advise: draft advice from the supplied guideline snippets. The offline
   `RuleBasedAdvisor` matches snippet keywords to the query. `LlmAdvisor` sends
   the work to a language model through a small `ChatClient` interface.
3. Ground: drop any sentence that does not cite a supplied snippet, and record
   what was dropped for review.

## Run it
    uv sync
    uv run python -m healthcare_agent.cli examples/query.json examples/guidelines.json

## Model-backed advice
Implement `ChatClient.complete(prompt)` with your provider's client and pass
`LlmAdvisor(client)` to `advise`. Read the key from the environment; see
`.env.example`.

## Limitations and scope
- This is not a medical device and gives no diagnosis. It organises guidance for
  a clinician to confirm.
- The triage symptom lists are a floor for a demo, not a validated protocol.
- Keyword retrieval cannot read a guideline phrased without its terms; it is a
  baseline for offline runs and tests.

## Development
Developed 2025, open sourced 2026. The tests in `tests/cases/` are the
specification: the expected answers come first, the code matches them. Run
`uv run pytest`.

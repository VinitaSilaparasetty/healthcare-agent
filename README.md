# Health guidance agent

An agentic assistant for personal health questions, built so the two ways it
could do harm are closed off. It triages reported symptoms before anything else,
and it only returns advice that cites a supplied clinical guideline.

## What this is, and what it is not
This is production-grade software: the pipeline is typed and tested, external
input is validated, the model call is resilient, and every answer is recorded.
It is **not** a medical device and **not** clinically validated.

- It gives **no diagnosis**. It organises guidance for a clinician to confirm,
  and every answer carries a clinician-confirmation disclaimer.
- The triage symptom lists and the guideline snippets are a **demo floor**. They
  need qualified clinical validation before any real use.
- "Production-grade" here means the software is robust and the triage and
  grounding gates are enforced and tested. It does **not** mean the clinical
  content is validated.

No benchmark or accuracy figure is claimed anywhere, because none has been
measured.

## Why
Two failures matter here: missing an emergency, and giving confident advice with
nothing behind it. So triage runs first, and a red-flag symptom escalates to
emergency whatever else is reported. Advice that does not cite a guideline
snippet is dropped, not shown. Every answer carries a clinician-confirmation
disclaimer.

## How it works
1. Triage: map the symptoms to self-care, routine, urgent or emergency. Urgent or
   above stops here, before any model call, because the only safe output is to
   seek care.
2. Advise: draft advice from the supplied guideline snippets. The offline
   `RuleBasedAdvisor` matches snippet keywords to the query. `LlmAdvisor` sends
   the work to a language model through a small `ChatClient` interface.
3. Ground: drop any sentence that does not cite a supplied snippet, and record
   what was dropped for review.

The triage and grounding steps stay authoritative around the model. Triage runs
before any model call, and whatever the model returns still passes through
grounding, so an ungrounded sentence is dropped whoever wrote it.

## Run the CLI
    uv sync
    uv run health-advise examples/query.json examples/guidelines.json

The CLI runs offline with the rule-based advisor by default, so it needs no
model and no network. Every run is validated and written to a SQLite audit
trail (`--audit path.db`).

![Example run: a routine headache gets cited advice, chest pain escalates to emergency and skips advice](assets/demo.svg)

A routine headache returns one guideline-cited sentence. Chest pain triages to
emergency, so the advice step is skipped entirely and the only output is to seek
care. Both answers carry the clinician-confirmation disclaimer.

## Model-backed advice
Pass `--provider ollama` (or set `ADVISOR_PROVIDER=ollama`) to draft advice with
a local Ollama model. The call has a timeout and bounded retries with
exponential backoff; if the model is unreachable the advisor falls back to the
deterministic rule-based path, so an answer is always produced. The provider is
chosen through configuration and the transport is injected, so Vertex AI,
Gemini or Claude can drop in as a new transport. There is no paid provider by
default and no key is read in code; a paid run must be set up deliberately.

## REST service
Install the optional `api` extra and run the service:

    uv sync --extra api
    uv run uvicorn healthcare_agent.api:create_app --factory

`GET /health` is a liveness probe. `POST /advise` takes a query and guidelines,
validates them, runs the pipeline and returns the recommendation. Malformed or
oversized input is rejected with a field-named 422.

## Docker
`docker compose up` builds the service and starts a local Ollama beside it. Pull
the model once with `docker compose exec ollama ollama pull qwen2.5-coder:3b`.
Until it is pulled the service still answers, by falling back to the rule-based
advisor.

## Configuration
Every setting has a safe default that keeps the agent offline and free. Copy
`.env.example` to `.env` and override what you need; nothing is read in code as a
literal.

## Limitations and scope
- This is not a medical device and gives no diagnosis. It organises guidance for
  a clinician to confirm.
- The triage symptom lists are a floor for a demo, not a validated protocol.
- Keyword retrieval cannot read a guideline phrased without its terms; it is a
  baseline for offline runs and tests.

## Development
Developed 2025, open sourced 2026. The tests in `tests/cases/` are the
specification: the expected answers come first, the code matches them. Run
`uv run pytest`. See `DECISIONS.md` for the design choices and `CHANGELOG.md`
for what changed.

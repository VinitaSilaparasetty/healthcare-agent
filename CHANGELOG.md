# Changelog

All notable changes are recorded here. The format follows Keep a Changelog, and
the project uses semantic versioning.

## [0.2.0] - 2026-12-29

### Added
- Ollama chat client behind the existing `ChatClient` interface, with a
  per-call timeout, bounded retries and exponential backoff, and a provider
  factory that keeps the choice configurable and never wires a paid API.
- Fallback advisor that drops to the deterministic rule-based path on any model
  error, so a patient is never left without an answer when the model is down.
  The model path still runs after triage and its output still passes through
  grounding, so the fallback cannot bypass either guardrail.
- Input validation that turns raw query and guideline JSON into typed records
  with size bounds, rejecting malformed or oversized input with a clear,
  field-named error.
- SQLite audit trail recording each recommendation with its triage level, the
  sentences kept as grounded, the ones dropped as ungrounded and a timestamp.
- Structured JSON logging, one object per line.
- FastAPI service with `/health` and `/advise`, as an optional `api` extra,
  alongside the existing CLI.
- Dockerfile and Docker Compose wiring the service to a local Ollama.
- GitHub Actions CI running ruff, mypy, the ai_tells checks and pytest with a
  coverage gate.
- Twelve-factor configuration through environment variables, with an expanded
  `.env.example`.

### Changed
- The CLI now validates input, selects a provider (rule-based by default), logs
  as JSON and writes every run to the audit trail.

## [0.1.0] - 2026

### Added
- Initial pipeline: triage, keyword and LLM advisors, guideline grounding, a
  CLI, spec-first case-table tests, the MIT license and PyPI packaging.

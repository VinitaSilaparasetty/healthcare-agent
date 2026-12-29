"""A small FastAPI service exposing the guidance pipeline over REST.

Typed request and response models mirror the domain. /health is a liveness
probe. /advise validates the payload, runs triage and grounded advice and
records the decision to the audit trail, then returns the recommendation. The
service is optional: install the 'api' extra to use it; the core library and
the CLI need none of it.

Run it with: uvicorn healthcare_agent.api:create_app --factory
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from healthcare_agent.advisor import Advisor
from healthcare_agent.audit import AuditStore
from healthcare_agent.config import Settings, load_settings
from healthcare_agent.factory import build_advisor
from healthcare_agent.models import Recommendation
from healthcare_agent.service import advise_and_record
from healthcare_agent.validation import InvalidInputError, validate_guidelines, validate_query

UNPROCESSABLE = 422


class QueryIn(BaseModel):
    """The patient's reported symptoms and free-text question."""

    symptoms: list[str] = Field(default_factory=list)
    question: str = ""


class GuidelineIn(BaseModel):
    """One clinical guideline snippet in an advise request."""

    snippet_id: str
    text: str
    keywords: list[str] = Field(default_factory=list)


class AdviseRequest(BaseModel):
    """The body of a POST /advise call."""

    query: QueryIn
    guidelines: list[GuidelineIn]


class AdviseResponse(BaseModel):
    """The recommendation returned by POST /advise."""

    escalation: str
    escalation_message: str
    grounded_advice: list[str]
    dropped_claims: list[str]
    disclaimer: str


class Health(BaseModel):
    """The body of GET /health."""

    status: str
    provider: str


def _to_response(recommendation: Recommendation) -> AdviseResponse:
    """Render a recommendation as the REST response body."""
    return AdviseResponse(
        escalation=recommendation.escalation.name,
        escalation_message=recommendation.escalation_message,
        grounded_advice=list(recommendation.grounded_advice),
        dropped_claims=list(recommendation.dropped_claims),
        disclaimer=recommendation.disclaimer,
    )


def create_app(
    settings: Settings | None = None,
    store: AuditStore | None = None,
    advisor: Advisor | None = None,
) -> FastAPI:
    """Build the FastAPI app, wiring the audit store and advisor from settings.

    Each dependency can be injected, so a test runs the real endpoints against a
    deterministic advisor and a temporary store with no network.
    """
    active_settings = settings or load_settings()
    audit_store = store or AuditStore(active_settings.audit_path)
    active_advisor = advisor or build_advisor(active_settings)
    app = FastAPI(title="Health guidance service")

    @app.get("/health")
    def health() -> Health:
        """Report that the service is up and which provider it advises with."""
        return Health(status="ok", provider=active_settings.provider)

    @app.post("/advise")
    def advise_endpoint(request: AdviseRequest) -> AdviseResponse:
        """Validate the payload, run the pipeline and return the recommendation."""
        try:
            query = validate_query(request.query.model_dump())
            guidelines = validate_guidelines([item.model_dump() for item in request.guidelines])
        except InvalidInputError as error:
            raise HTTPException(
                status_code=UNPROCESSABLE, detail={"field": error.field, "message": str(error)}
            ) from error
        recommendation = advise_and_record(query, guidelines, active_advisor, audit_store)
        return _to_response(recommendation)

    return app

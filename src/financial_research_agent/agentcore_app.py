"""Amazon Bedrock AgentCore Runtime entry point."""

from typing import Any

from bedrock_agentcore import BedrockAgentCoreApp
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from starlette.exceptions import HTTPException

from financial_research_agent.config import Settings
from financial_research_agent.logging_config import configure_logging
from financial_research_agent.runtime import build_live_graph
from financial_research_agent.workflow import (
    ResearchGraph,
    generate_report,
)

app = BedrockAgentCoreApp()
tracer = trace.get_tracer(__name__)


class InvalidRequestError(ValueError):
    """Raised when an AgentCore invocation payload is invalid."""


def handle_request(
    request: object,
    *,
    graph: ResearchGraph | None = None,
) -> dict[str, Any]:
    """Validate one runtime request and return a JSON-compatible report."""
    with tracer.start_as_current_span(
        "financial_research.validate_request",
    ) as span:
        span.set_attribute("request.is_object", isinstance(request, dict))
        if not isinstance(request, dict):
            span.set_attribute("request.valid", False)
            span.set_status(Status(StatusCode.ERROR, "non_object_request"))
            raise InvalidRequestError("Request body must be a JSON object")

        company_query = request.get("company_query")
        span.set_attribute("company_query.is_string", isinstance(company_query, str))
        if not isinstance(company_query, str) or not company_query.strip():
            span.set_attribute("request.valid", False)
            span.set_status(Status(StatusCode.ERROR, "invalid_company_query"))
            raise InvalidRequestError("company_query must be a non-empty string")

        span.set_attribute("request.valid", True)
        span.set_attribute("company_query.length", len(company_query.strip()))

    active_graph = graph
    if active_graph is None:
        settings = Settings.from_env()
        configure_logging(settings.log_level)
        active_graph = build_live_graph(settings)

    report = generate_report(company_query, active_graph)
    return {
        "report": report.markdown,
        "sources": list(report.sources),
    }


@app.entrypoint
def invoke(request: object) -> dict[str, Any]:
    """Expose the financial research workflow to AgentCore Runtime."""
    try:
        return handle_request(request)
    except InvalidRequestError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


if __name__ == "__main__":
    app.run()

"""Amazon Bedrock AgentCore Runtime entry point."""

from typing import Any

from bedrock_agentcore import BedrockAgentCoreApp
from starlette.exceptions import HTTPException

from financial_research_agent.config import Settings
from financial_research_agent.logging_config import configure_logging
from financial_research_agent.runtime import build_live_graph
from financial_research_agent.workflow import (
    ResearchGraph,
    generate_report,
)

app = BedrockAgentCoreApp()


class InvalidRequestError(ValueError):
    """Raised when an AgentCore invocation payload is invalid."""


def handle_request(
    request: object,
    *,
    graph: ResearchGraph | None = None,
) -> dict[str, Any]:
    """Validate one runtime request and return a JSON-compatible report."""
    if not isinstance(request, dict):
        raise InvalidRequestError("Request body must be a JSON object")

    company_query = request.get("company_query")
    if not isinstance(company_query, str) or not company_query.strip():
        raise InvalidRequestError("company_query must be a non-empty string")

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

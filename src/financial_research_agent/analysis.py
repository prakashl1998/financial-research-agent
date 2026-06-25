"""OpenAI-backed analysis node for grounded financial reports."""

from typing import Any, Protocol

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from financial_research_agent.models import ResearchReport, SearchResult
from financial_research_agent.state import ResearchState

tracer = trace.get_tracer(__name__)

SYSTEM_INSTRUCTIONS = """\
You are an educational financial research analyst.

Use only the supplied search evidence. Do not use unstated knowledge.
Never complete truncated figures, dates, quotations, or claims by guessing.
When evidence is incomplete, ambiguous, or conflicting, say so clearly.
Do not provide personalized financial advice or buy/sell recommendations.

Write concise Markdown with these headings:
# <Company> Financial Research
## Company overview
## Financial highlights
## Recent developments
## Material risks
## Bull case
## Bear case
## Sources
## Educational notice

Every factual claim must be supported by the supplied evidence.
The educational notice must say this is for educational purposes and is not
investment advice.
"""


class ParsedResponse(Protocol):
    """The parsed response value used by the analysis node."""

    output_parsed: ResearchReport | None


class OpenAIResponses(Protocol):
    """The single Responses API operation used by the analysis node."""

    def parse(self, **arguments: Any) -> ParsedResponse: ...


class OpenAIClient(Protocol):
    """An OpenAI-compatible client exposing the Responses API."""

    responses: OpenAIResponses


class AnalysisError(RuntimeError):
    """Raised when evidence or model output cannot produce a report."""


def format_search_evidence(
    company_query: str,
    results: tuple[SearchResult, ...],
) -> str:
    """Format normalized search results as the model's only evidence."""
    sections = [f"Company requested: {company_query}"]
    for index, result in enumerate(results, start=1):
        sections.append(
            "\n".join(
                (
                    f"Source {index}",
                    f"Title: {result.title}",
                    f"URL: {result.url}",
                    f"Content: {result.content}",
                )
            )
        )
    return "\n\n".join(sections)


def analyze_company(
    state: ResearchState,
    client: OpenAIClient,
    *,
    model: str,
) -> dict[str, ResearchReport]:
    """Analyze search evidence and return the report state update."""
    with tracer.start_as_current_span("financial_research.analyze_company") as span:
        search_results = state.get("search_results", ())
        span.set_attribute("analysis.evidence_source_count", len(search_results))
        span.set_attribute("analysis.model", model)
        span.set_attribute("analysis.max_output_tokens", 1800)
        if not search_results:
            span.set_status(Status(StatusCode.ERROR, "missing_search_results"))
            raise AnalysisError("Search results are required before analysis")

        try:
            response = client.responses.parse(
                model=model,
                instructions=SYSTEM_INSTRUCTIONS,
                input=format_search_evidence(state["company_query"], search_results),
                text_format=ResearchReport,
                max_output_tokens=1800,
                store=False,
            )
        except Exception as error:
            span.record_exception(error)
            span.set_status(Status(StatusCode.ERROR, type(error).__name__))
            raise

        if response.output_parsed is None:
            span.set_status(Status(StatusCode.ERROR, "missing_parsed_report"))
            raise AnalysisError("OpenAI returned no parsed research report")

        allowed_sources = {str(result.url) for result in search_results}
        report_sources = {str(source) for source in response.output_parsed.sources}
        unsupported_sources = report_sources - allowed_sources
        span.set_attribute("analysis.report_source_count", len(report_sources))
        span.set_attribute(
            "analysis.unsupported_source_count", len(unsupported_sources)
        )
        if unsupported_sources:
            span.set_status(Status(StatusCode.ERROR, "unsupported_sources"))
            raise AnalysisError("OpenAI returned unsupported source URLs")

        return {"report": response.output_parsed}

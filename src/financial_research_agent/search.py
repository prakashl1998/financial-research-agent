"""Tavily-backed search node for company financial research."""

from typing import Any, Protocol

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from financial_research_agent.models import SearchResult
from financial_research_agent.state import ResearchState

tracer = trace.get_tracer(__name__)


class TavilySearchClient(Protocol):
    """The single Tavily client operation used by the search node."""

    def search(self, query: str, **options: Any) -> dict[str, Any]: ...


class SearchError(RuntimeError):
    """Raised when search cannot provide evidence for analysis."""


def search_company(
    state: ResearchState,
    client: TavilySearchClient,
) -> dict[str, tuple[SearchResult, ...]]:
    """Search for company financial information and normalize the results."""
    with tracer.start_as_current_span("financial_research.search_company") as span:
        company_query = state["company_query"].strip()
        span.set_attribute("company_query.length", len(company_query))
        if not company_query:
            span.set_status(Status(StatusCode.ERROR, "empty_company_query"))
            raise SearchError("Company ticker or name is required")

        query = (
            f"{company_query} latest earnings revenue net income cash flow growth "
            "risks recent developments financial performance"
        )
        try:
            response = client.search(
                query,
                topic="finance",
                search_depth="advanced",
                chunks_per_source=3,
                max_results=5,
                include_answer=False,
                include_raw_content=False,
            )
        except Exception as error:
            span.record_exception(error)
            span.set_status(Status(StatusCode.ERROR, type(error).__name__))
            raise

        results = tuple(
            SearchResult(
                title=result["title"],
                url=result["url"],
                content=result["content"],
            )
            for result in response["results"]
        )
        span.set_attribute("search.result_count", len(results))
        span.set_attribute("search.max_results", 5)
        span.set_attribute("search.topic", "finance")
        span.set_attribute("search.depth", "advanced")
        if not results:
            span.set_status(Status(StatusCode.ERROR, "no_search_results"))
            raise SearchError(f"No search results found for {company_query!r}")
        return {"search_results": results}

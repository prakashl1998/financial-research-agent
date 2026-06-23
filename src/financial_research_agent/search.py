"""Tavily-backed search node for company financial research."""

from typing import Any, Protocol

from financial_research_agent.models import SearchResult
from financial_research_agent.state import ResearchState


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
    company_query = state["company_query"].strip()
    if not company_query:
        raise SearchError("Company ticker or name is required")

    query = (
        f"{company_query} latest earnings revenue net income cash flow growth "
        "risks recent developments financial performance"
    )
    response = client.search(
        query,
        topic="finance",
        search_depth="advanced",
        chunks_per_source=3,
        max_results=5,
        include_answer=False,
        include_raw_content=False,
    )
    results = tuple(
        SearchResult(
            title=result["title"],
            url=result["url"],
            content=result["content"],
        )
        for result in response["results"]
    )
    if not results:
        raise SearchError(f"No search results found for {company_query!r}")
    return {"search_results": results}

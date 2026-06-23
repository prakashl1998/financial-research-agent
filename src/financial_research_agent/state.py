"""Minimal state passed between future LangGraph nodes."""

from typing import NotRequired, Required, TypedDict

from financial_research_agent.models import ResearchReport, SearchResult


class ResearchState(TypedDict):
    """Data available as the search and analysis nodes execute."""

    company_query: Required[str]
    search_results: NotRequired[tuple[SearchResult, ...]]
    report: NotRequired[ResearchReport]

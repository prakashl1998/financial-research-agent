"""Construction of live external clients and the production graph."""

from openai import OpenAI
from tavily import TavilyClient

from financial_research_agent.config import Settings
from financial_research_agent.graph import build_research_graph


def build_live_graph(settings: Settings):
    """Build the research graph with configured live provider clients."""
    tavily_client = TavilyClient(api_key=settings.require_tavily_api_key())
    openai_client = OpenAI(api_key=settings.require_openai_api_key())
    return build_research_graph(
        tavily_client=tavily_client,
        openai_client=openai_client,
        model=settings.openai_model,
    )

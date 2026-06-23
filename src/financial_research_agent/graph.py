"""LangGraph orchestration for the financial research workflow."""

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from financial_research_agent.analysis import OpenAIClient, analyze_company
from financial_research_agent.search import TavilySearchClient, search_company
from financial_research_agent.state import ResearchState


def build_research_graph(
    *,
    tavily_client: TavilySearchClient,
    openai_client: OpenAIClient,
    model: str,
) -> CompiledStateGraph:
    """Build the deterministic search-then-analysis workflow."""

    def search_node(state: ResearchState) -> dict:
        return search_company(state, tavily_client)

    def analysis_node(state: ResearchState) -> dict:
        return analyze_company(state, openai_client, model=model)

    builder = StateGraph(ResearchState)
    builder.add_node("search", search_node)
    builder.add_node("analyze", analysis_node)
    builder.add_edge(START, "search")
    builder.add_edge("search", "analyze")
    builder.add_edge("analyze", END)
    return builder.compile()

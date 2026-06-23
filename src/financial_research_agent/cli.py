"""Command-line interface for the financial research agent."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from financial_research_agent.config import Settings
from financial_research_agent.logging_config import configure_logging
from financial_research_agent.runtime import build_live_graph
from financial_research_agent.workflow import ResearchGraph, run_research


def main(
    argv: Sequence[str] | None = None,
    *,
    graph: ResearchGraph | None = None,
    output_dir: Path = Path("outputs"),
) -> int:
    """Parse arguments, run the graph, and save the financial report."""
    settings = Settings.from_env()
    configure_logging(settings.log_level)

    parser = argparse.ArgumentParser(
        prog="financial-research",
        description="Create an educational financial research report.",
    )
    parser.add_argument("company", help="US public-company ticker or name")
    args = parser.parse_args(argv)

    company_query = args.company.strip()
    if not company_query:
        parser.error("Company ticker or name is required")

    active_graph = graph or build_live_graph(settings)
    run_research(company_query, active_graph, output_dir=output_dir)
    return 0

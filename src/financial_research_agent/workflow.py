"""Application workflow for invoking the graph and saving its report."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from financial_research_agent.models import ResearchReport
from financial_research_agent.state import ResearchState


class ResearchGraph(Protocol):
    """The compiled graph operation used by the application."""

    def invoke(self, state: ResearchState) -> ResearchState: ...


@dataclass(frozen=True)
class ResearchRun:
    """The completed report and its saved output location."""

    report: ResearchReport
    output_path: Path


def generate_report(
    company_query: str,
    graph: ResearchGraph,
) -> ResearchReport:
    """Invoke the graph and return its completed report."""
    normalized_query = company_query.strip()
    if not normalized_query:
        raise ValueError("Company ticker or name is required")

    final_state = graph.invoke({"company_query": normalized_query})
    report = final_state.get("report")
    if report is None:
        raise RuntimeError("Research graph completed without a report")
    return report


def _output_slug(company_query: str) -> str:
    """Convert a company query into a filesystem-safe output name."""
    slug = re.sub(r"[^a-z0-9]+", "-", company_query.lower()).strip("-")
    return slug or "company"


def run_research(
    company_query: str,
    graph: ResearchGraph,
    *,
    output_dir: Path,
) -> ResearchRun:
    """Invoke the graph, print the report, and save the Markdown output."""
    report = generate_report(company_query, graph)

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{_output_slug(company_query.strip())}-report.md"
    output_path.write_text(report.markdown)
    print(report.markdown)
    return ResearchRun(report=report, output_path=output_path)

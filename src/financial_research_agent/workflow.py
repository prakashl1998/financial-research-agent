"""Application workflow for invoking the graph and saving its report."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from financial_research_agent.models import ResearchReport
from financial_research_agent.state import ResearchState

tracer = trace.get_tracer(__name__)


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
    with tracer.start_as_current_span("financial_research.generate_report") as span:
        normalized_query = company_query.strip()
        span.set_attribute("company_query.length", len(normalized_query))
        if not normalized_query:
            span.set_status(Status(StatusCode.ERROR, "empty_company_query"))
            raise ValueError("Company ticker or name is required")

        try:
            final_state = graph.invoke({"company_query": normalized_query})
        except Exception as error:
            span.record_exception(error)
            span.set_status(Status(StatusCode.ERROR, type(error).__name__))
            raise

        report = final_state.get("report")
        if report is None:
            span.set_status(Status(StatusCode.ERROR, "missing_report"))
            raise RuntimeError("Research graph completed without a report")

        span.set_attribute("report.source_count", len(report.sources))
        span.set_attribute("report.markdown_length", len(report.markdown))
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

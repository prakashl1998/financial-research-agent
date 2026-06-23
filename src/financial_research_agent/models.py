"""Small validated contracts shared by the search and analysis nodes."""

from typing import Annotated

from pydantic import (
    AnyUrl,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    TypeAdapter,
    field_validator,
)

NonBlankText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class AppModel(BaseModel):
    """Common rules for the application's small data contracts."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class SearchResult(AppModel):
    """One normalized result returned by the search node."""

    title: NonBlankText
    url: AnyUrl
    content: NonBlankText


class ResearchReport(AppModel):
    """The Markdown report produced by the analysis node."""

    markdown: NonBlankText
    sources: tuple[str, ...] = Field(min_length=1)

    @field_validator("sources", mode="before")
    @classmethod
    def validate_source_urls(cls, sources: object) -> tuple[str, ...]:
        """Validate URLs locally without adding unsupported JSON Schema formats."""
        adapter = TypeAdapter(AnyUrl)
        if not isinstance(sources, (list, tuple)):
            raise ValueError("sources must be a list or tuple of URLs")
        return tuple(str(adapter.validate_python(source)) for source in sources)

"""Centralized application configuration."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Environment-backed settings used by application entry points."""

    openai_model: str
    log_level: str
    openai_api_key: str | None = field(repr=False)
    tavily_api_key: str | None = field(repr=False)

    def require_openai_api_key(self) -> str:
        """Return the OpenAI key or fail when live analysis is requested."""
        if not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required for live analysis")
        return self.openai_api_key

    def require_tavily_api_key(self) -> str:
        """Return the Tavily key or fail when live search is requested."""
        if not self.tavily_api_key:
            raise ValueError("TAVILY_API_KEY is required for live search")
        return self.tavily_api_key

    @classmethod
    def from_env(cls, *, load_dotenv_file: bool = True) -> "Settings":
        """Load settings from process variables and an optional local `.env`."""
        if load_dotenv_file:
            load_dotenv()

        return cls(
            openai_model=os.getenv("OPENAI_MODEL") or "gpt-5.4-mini",
            log_level=(os.getenv("LOG_LEVEL") or "INFO").upper(),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            tavily_api_key=os.getenv("TAVILY_API_KEY"),
        )

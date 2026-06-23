"""Logging configuration shared by application entry points."""

import logging


def configure_logging(level: str) -> None:
    """Configure concise application logs at the requested level."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        force=True,
    )

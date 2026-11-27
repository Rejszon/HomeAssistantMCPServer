"""Logging configuration for the stdio MCP transport."""

import logging
import sys


def configure_logging(level: int = logging.INFO) -> None:
    """Configure application logs to go to stderr, keeping stdout free for MCP."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
        force=True,
    )

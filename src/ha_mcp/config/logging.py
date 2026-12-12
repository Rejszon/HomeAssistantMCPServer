"""Logging configuration shared by MCP transports."""

import logging
from logging.config import dictConfig

from rich.console import Console
from rich.highlighter import RegexHighlighter

from ha_mcp.config.settings import LogLevel


class _ToolNameHighlighter(RegexHighlighter):
    """Emphasize the tool name without interpreting arguments as Rich markup."""

    highlights = [r"^Tool (?P<bold>\S+)"]


def configure_logging(tool_level: LogLevel = "INFO", system_level: LogLevel = "OFF") -> None:
    """Configure independent tool and system logs written to stderr."""
    levels = logging.getLevelNamesMapping() | {"OFF": logging.CRITICAL + 1}
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "tool_message": {"format": "%(message)s"},
                "console": {
                    "format": "%(asctime)s %(levelname)-7s %(name)s: %(message)s",
                    "datefmt": "%H:%M:%S",
                },
            },
            "handlers": {
                "tools": {
                    "class": "rich.logging.RichHandler",
                    "level": levels[tool_level],
                    "formatter": "tool_message",
                    "console": Console(stderr=True),
                    "highlighter": _ToolNameHighlighter(),
                    "log_time_format": "%H:%M:%S",
                    "omit_repeated_times": False,
                    "show_path": False,
                    "markup": False,
                    "keywords": [],
                },
                "system": {
                    "class": "logging.StreamHandler",
                    "level": levels[system_level],
                    "formatter": "console",
                    "stream": "ext://sys.stderr",
                },
            },
            "loggers": {
                "ha_mcp.tools": {
                    "level": levels[tool_level],
                    "handlers": ["tools"],
                    "propagate": False,
                },
                "fastmcp": {
                    "level": "NOTSET",
                    "handlers": [],
                    "propagate": True,
                },
            },
            "root": {
                "level": levels[system_level],
                "handlers": ["system"],
            },
        }
    )

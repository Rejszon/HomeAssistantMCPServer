"""Command-line options for starting the MCP server."""

from argparse import Action, ArgumentParser
from typing import Any, get_args

from pydantic import Field, ValidationError
from pydantic_settings import (
    BaseSettings,
    CliSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

from ha_mcp.config.settings import LogLevel, Settings

_LOG_LEVEL_HELP = f"Allowed values are {', '.join(get_args(LogLevel.__value__))}."


class CliOptions(BaseSettings):
    """Start the Home Assistant MCP server.

    If you omit an option, the server checks the corresponding environment
    variable first, then the .env file.
    """

    model_config = SettingsConfigDict(cli_prog_name="ha-mcp", cli_hide_none_type=True)

    tool_log_level: str | None = Field(
        default="INFO",
        validation_alias="tool-log",
        description=f"Tool log level. {_LOG_LEVEL_HELP}",
    )
    system_log_level: str | None = Field(
        default="INFO",
        validation_alias="system-log",
        description=f"System log level. {_LOG_LEVEL_HELP}",
    )
    ha_url: str | None = Field(
        default="http://127.0.0.1:8123",
        validation_alias="ha-url",
        description="Home Assistant base URL.",
    )
    read_only: bool | None = Field(
        default=None,
        validation_alias="read-only",
        description="Disable action execution. Use true or false.",
    )
    blocked_domains: list[str] | None = Field(
        default=None,
        validation_alias="blocked-domains",
        description="Comma-separated action domains to block. Pass [] to clear the list.",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Read only CLI options and leave configuration sources to Settings."""
        return ()


def _add_cli_argument(parser: ArgumentParser, *args: str, **kwargs: Any) -> Action:
    """Hide CLI defaults in help because runtime settings can come from the environment."""
    help_text = kwargs.get("help")
    if isinstance(help_text, str) and help_text.endswith(")"):
        kwargs["help"] = help_text.rsplit(" (default: ", maxsplit=1)[0]
    return parser.add_argument(*args, **kwargs)


def load_settings() -> Settings:
    """Validate settings with explicitly supplied CLI overrides."""
    try:
        cli_source: CliSettingsSource[CliOptions] = CliSettingsSource(
            CliOptions, cli_parse_args=True, add_argument_method=_add_cli_argument
        )
        options = CliOptions(_cli_settings_source=cli_source)
        return Settings(**options.model_dump(exclude_unset=True))
    except ValidationError as error:
        details = "\n".join(
            f"  {'.'.join(map(str, issue['loc']))}: {issue['msg']}"
            for issue in error.errors(include_input=False, include_url=False)
        )
        raise SystemExit(f"Invalid server configuration:\n{details}") from None

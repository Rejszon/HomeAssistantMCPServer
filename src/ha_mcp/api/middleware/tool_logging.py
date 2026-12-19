"""Log tool inputs, outcomes and elapsed time without changing their results."""

import json
import logging
from time import perf_counter
from uuid import uuid4

from anyio import get_cancelled_exc_class
from fastmcp.exceptions import FastMCPError
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools.base import ToolResult
from mcp_types import CallToolRequestParams

logger = logging.getLogger("ha_mcp.tools")


class ToolLoggingMiddleware(Middleware):
    """Observe all tools, including failed validation and returned error results.

    Each invocation gets its own ID, independent of client request IDs that
    may overlap across connections. Full response serialization is DEBUG-only.
    """

    async def on_call_tool(
        self,
        context: MiddlewareContext[CallToolRequestParams],
        call_next: CallNext[CallToolRequestParams, ToolResult],
    ) -> ToolResult:
        tool_name = context.message.name
        call_id = uuid4().hex
        started = perf_counter()
        if logger.isEnabledFor(logging.INFO):
            logger.info(
                "Tool %s started call_id=%s arguments=%s",
                tool_name,
                call_id,
                json.dumps(context.message.arguments or {}, ensure_ascii=False, default=str),
            )

        try:
            result = await call_next(context)
        except get_cancelled_exc_class():
            logger.warning(
                "Tool %s cancelled call_id=%s duration_ms=%.2f",
                tool_name,
                call_id,
                (perf_counter() - started) * 1000,
            )
            raise
        except Exception as error:
            logger.error(
                "Tool %s failed call_id=%s duration_ms=%.2f error=%s",
                tool_name,
                call_id,
                (perf_counter() - started) * 1000,
                error,
                exc_info=not isinstance(error, FastMCPError),
            )
            raise

        duration_ms = (perf_counter() - started) * 1000
        if result.is_error:
            error_text = " ".join(block.text for block in result.content if block.type == "text")
            logger.error(
                "Tool %s failed call_id=%s duration_ms=%.2f error=%s",
                tool_name,
                call_id,
                duration_ms,
                error_text or "Tool returned an error result.",
            )
        else:
            logger.info(
                "Tool %s completed call_id=%s duration_ms=%.2f summary=%s",
                tool_name,
                call_id,
                duration_ms,
                _summarize_result(result),
            )

        if logger.isEnabledFor(logging.DEBUG):
            payload = (
                result.structured_content
                if result.structured_content is not None
                else [
                    block.model_dump(mode="json", by_alias=True, exclude_none=True)
                    for block in result.content
                ]
            )
            logger.debug(
                "Tool %s result call_id=%s result=\n%s",
                tool_name,
                call_id,
                json.dumps(payload, ensure_ascii=False, indent=2),
            )
        return result


def _summarize_result(result: ToolResult) -> str:
    """Describe the output size without putting the full payload in INFO logs."""
    if result.structured_content is not None:
        payload = result.structured_content.get("result", result.structured_content)
        if isinstance(payload, list):
            return f"{len(payload)} items"
        if isinstance(payload, dict):
            return f"{len(payload)} fields"
    return f"{len(result.content)} content blocks"

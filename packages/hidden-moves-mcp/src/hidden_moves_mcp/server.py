"""MCP tools backed by the neutral Hidden Moves catalog."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Mapping
from dataclasses import replace
from functools import partial
from math import isfinite
from threading import BoundedSemaphore

from expose_mcp import RequestContext, Server, Tool, ToolResult, serve_stdio
from expose_mcp.rpc import JSONObject

from hidden_moves.adapters import CapabilityArgumentError, CapabilityCatalog, CapabilityResultError

__all__ = ["MCPAdapter", "serve_stdio"]

_HINT_NAMES = {
    "read_only": "readOnlyHint",
    "destructive": "destructiveHint",
    "idempotent": "idempotentHint",
    "external": "openWorldHint",
}


class MCPAdapter:
    """Export and dispatch exactly the catalog's selected capabilities."""

    def __init__(
        self,
        catalog: CapabilityCatalog,
        *,
        tool_names: Mapping[str, str] | None = None,
        offload_sync: bool = False,
        call_timeout: float | None = None,
        max_sync_workers: int = 16,
    ) -> None:
        if not isinstance(offload_sync, bool):
            raise ValueError("offload_sync must be a boolean.")
        if call_timeout is not None and (
            type(call_timeout) not in (int, float)
            or not isfinite(call_timeout) or not 0 < call_timeout <= 120
        ):
            raise ValueError("call_timeout must be finite and between 0 and 120 seconds.")
        if type(max_sync_workers) is not int or not 1 <= max_sync_workers <= 64:
            raise ValueError("max_sync_workers must be between 1 and 64.")
        self._offload_sync = offload_sync
        self._call_timeout = call_timeout
        self._slots = BoundedSemaphore(max_sync_workers)
        self.catalog = catalog
        aliases = dict(tool_names or {})
        selected = {definition.name for definition in catalog.definitions()}
        if set(aliases) - selected:
            raise ValueError("Tool aliases must reference selected capabilities.")
        self._tools: dict[str, Tool] = {}
        for definition in catalog.definitions():
            name = aliases.get(definition.name, definition.name)
            if not isinstance(name, str):
                raise ValueError("MCP tool aliases must be strings.")
            data = definition.to_dict()
            hints = {
                _HINT_NAMES[key]: value for key, value in definition.annotations.to_dict().items()
                if value is not None
            }
            tool = Tool(
                name=name,
                handler=partial(self._call_tool, definition.name, name),
                description=definition.description,
                input_schema=data["input_schema"],
                output_schema={
                    "type": "object",
                    "properties": {"result": data["output_schema"] or {}},
                    "required": ["result"],
                    "additionalProperties": False,
                },
                annotations=hints or None,
            )
            if tool.name in self._tools:
                raise ValueError(f"MCP tool name collision: {tool.name!r}.")
            self._tools[tool.name] = tool

    def tools(self) -> list[Tool]:
        return [replace(tool) for tool in self._tools.values()]

    async def _invoke_sync(self, name: str, arguments: JSONObject) -> object:
        if not self._slots.acquire(blocking=False):
            raise RuntimeError("Synchronous tool capacity exceeded.")

        def invoke() -> object:
            try:
                return self.catalog.invoke(name, arguments)
            finally:
                self._slots.release()

        try:
            worker = asyncio.get_running_loop().run_in_executor(None, invoke)
        except BaseException:
            self._slots.release()
            raise

        def discard_outcome(done: asyncio.Future[object]) -> None:
            if not done.cancelled() and done.exception() is None:
                result = done.result()
                if inspect.iscoroutine(result):
                    result.close()

        try:
            # A timed-out caller leaves its worker slot leased until the function returns.
            return await asyncio.shield(worker)
        except asyncio.CancelledError:
            if worker.done():
                discard_outcome(worker)
            else:
                worker.add_done_callback(discard_outcome)
            raise

    async def _call_tool(
        self, qualified_name: str, name: str, _context: RequestContext, arguments: JSONObject,
    ) -> ToolResult:
        try:
            async with asyncio.timeout(self._call_timeout):
                if self._offload_sync and not self.catalog.describe(qualified_name).is_async:
                    result = await self._invoke_sync(qualified_name, arguments)
                else:
                    result = self.catalog.invoke(qualified_name, arguments)
                if inspect.isawaitable(result):
                    result = await result
                value = self.catalog.serialize_result(qualified_name, result)
                return ToolResult.structured({"result": value})
        except (CapabilityArgumentError, CapabilityResultError) as error:
            return ToolResult.failure(str(error))
        except Exception as error:
            # Capability errors may include private client state.
            return ToolResult.failure(f"Capability {name!r} failed ({type(error).__name__}).")

    def server(self, name: str = "hidden-moves", *, version: str = "0.1.0") -> Server:
        return Server(name, version=version, tools=self.tools())

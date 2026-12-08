"""A bounded local ASGI host for selected Hidden Moves capabilities."""

from __future__ import annotations

from collections.abc import Mapping

from expose_mcp.http import Authorizer, HTTPApp

from hidden_moves.adapters import CapabilityCatalog

from .server import MCPAdapter

RequestAuthorizer = Authorizer


def create_http_app(
    catalog: CapabilityCatalog,
    *,
    authorize: RequestAuthorizer,
    name: str = "hidden-moves",
    version: str = "0.1.0",
    tool_names: Mapping[str, str] | None = None,
    call_timeout: float = 10,
    request_timeout: float = 30,
    max_concurrency: int = 16,
    max_request_body_size: int = 1024 * 1024,
    offload_sync: bool = True,
) -> HTTPApp:
    """Bind a selected catalog to an explicitly authorized loopback endpoint."""
    adapter = MCPAdapter(
        catalog, tool_names=tool_names, offload_sync=offload_sync, call_timeout=call_timeout,
        max_sync_workers=max_concurrency,
    )
    app = HTTPApp(
        adapter.server(name, version=version), authorize=authorize, request_timeout=request_timeout,
        max_concurrency=max_concurrency, max_request_body_size=max_request_body_size,
    )
    if call_timeout is None or call_timeout > request_timeout:
        raise ValueError("call_timeout must not exceed request_timeout.")
    return app


async def serve_http(app: HTTPApp, *, port: int = 8000) -> None:
    """Serve the local ASGI app using the optional HTTP runner."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("port must be between 1 and 65535.")
    try:
        import uvicorn
    except ImportError as error:
        raise RuntimeError("Install hidden-moves-mcp[http] to use serve_http().") from error
    config = uvicorn.Config(
        app, host="127.0.0.1", port=port, access_log=False, log_level="warning",
        proxy_headers=False, lifespan="on", timeout_keep_alive=5, timeout_graceful_shutdown=5,
    )
    await uvicorn.Server(config).serve()

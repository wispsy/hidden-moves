<table>
  <tr>
    <td valign="middle">
      <img src="https://raw.githubusercontent.com/wispsy/hidden-moves/main/packages/hidden-moves-mcp/docs/assets/hidden-moves-mcp-avatar.png" width="75" alt="hidden-moves-mcp mark" />
    </td>
    <td valign="middle">
      <h1>hidden-moves-mcp</h1>
      <a href="https://github.com/wispsy/hidden-moves/actions/workflows/tests.yml"><img src="https://img.shields.io/badge/CI%20%F0%9F%8D%91-private-blue" alt="CI 🍑 | private" /></a>
      <a href="https://pypi.org/project/hidden-moves-mcp/"><img src="https://img.shields.io/pypi/v/hidden-moves-mcp" alt="pypi | version" /></a>
      <a href="#quickstart"><img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="python | 3.11+" /></a>
    </td>
  </tr>
</table>

## Quickstart

```sh
python -m pip install hidden-moves-mcp
```

In a compatible [Evok](https://github.com/wispsy/evok) project, run
`ev add hidden-moves-mcp` followed by `ev install`.

Expose explicitly selected Hidden Moves capabilities through
[Expose MCP](https://github.com/wispsy/expose-mcp). The adapter uses the shared
catalog for validation and serialization and Expose MCP for protocol and transport.

```sh
python -m pip install hidden-moves-mcp==0.2.2
hidden-moves-mcp --help
```

The experimental 0.2.x adapter depends on `hidden-moves>=0.2.0,<0.3.0` and Python
3.11 or newer. Published GitHub releases use `v0.2.1-mcp` for this package in the
shared repository. `.github/workflows/release.yaml` builds only its distribution,
checks installed-wheel transports, and publishes in environment `pypi-mcp`.

## Local installation

From the repository root, with a qualified Expose MCP wheel or index release
available. Pass the path to the Expose MCP wheel to the install command when
testing a source candidate before its index publication.

```sh
uv venv /tmp/hidden-moves-mcp-env
uv pip install --python /tmp/hidden-moves-mcp-env/bin/python \
  . ./examples/text-plugin './packages/hidden-moves-mcp[http]' 'mcp==2.3.0'
/tmp/hidden-moves-mcp-env/bin/python -m unittest discover \
  -s packages/hidden-moves-mcp/tests -v
```

The reference Python SDK 2.3 is a test dependency used to verify clients over
real stdio and loopback HTTP. The adapter's standard install depends on Hidden
Moves and Expose MCP. The optional `http` extra installs Uvicorn for
`serve_http()`. An existing ASGI server can run the app directly.

The tested protocol revisions are 2025-11-25 and 2026-07-28. See the
[Expose MCP compatibility matrix](https://github.com/wispsy/expose-mcp/blob/main/docs/compatibility.md)
for individual transport and capability coverage.

## Configure a local stdio host

A host starts the installed executable and owns the subprocess:

```json
{
  "command": "/tmp/hidden-moves-mcp-env/bin/hidden-moves-mcp",
  "args": [
    "--plugin", "example-text",
    "--move", "example.text.repeat"
  ]
}
```

The `--move` option is required and repeatable. Only those names are listed and
callable. Providers must be explicitly enabled with `--plugin`; installing one
does not activate it. The executable begins with an empty registry and supplies
no target binding. Configure a Python host for target-bound providers. It waits for protocol input on
stdin and exits when its host closes the connection. Output on stdout is the
protocol stream; application logging belongs on stderr.

This is an executable local proof, without a public service or configured account.
The temporary environment is suitable for testing; install into a durable location
before configuring a host for regular use.

## Python setup and binding

```python
import asyncio

from hidden_moves import Moves
from hidden_moves.adapters import CapabilityCatalog
from hidden_moves_example_text import repeat_text
from hidden_moves_mcp import MCPAdapter, serve_stdio

moves = Moves()
moves.learn(repeat_text, name="repeat", namespace="example.text")
catalog = CapabilityCatalog(moves, ["example.text.repeat"])
server = MCPAdapter(catalog).server()

if __name__ == "__main__":
    asyncio.run(serve_stdio(server))
```

Applications can configure clients or targets before building the catalog. The
adapter consumes those bound callables and does not infer credentials or context.
The stdio adapter defaults to invoking synchronous functions in the request
handler and awaiting awaitable results there. `MCPAdapter` also accepts explicit
`offload_sync=True` and a finite `call_timeout` for hosts that need them. Client
resource setup and shutdown belong to the application.

## Local Streamable HTTP

```python
from hidden_moves_mcp import create_http_app, serve_http

async def authorize(request):
    # Check the application's local request grant without consuming the body.
    return await local_access_policy(request.headers)

app = create_http_app(catalog, authorize=authorize)
asyncio.run(serve_http(app, port=8000))
```

The application supplies an async authorizer that returns exactly `True` for each
allowed request. Missing grants, rejected grants and authorizer exceptions return
401 before protocol dispatch. It chooses credentials, request identity and the
selected catalog; no installed provider or account is activated implicitly.

`serve_http` binds to `127.0.0.1`. The Expose MCP ASGI app handles stateless
Streamable HTTP at `/mcp`, with JSON responses and loopback Host validation.
The adapter rejects requests with an Origin header by default. The same adapter
supplies schemas, annotations and `structuredContent: {"result": value}` over
HTTP and stdio. Unknown or unselected names return protocol errors.

Defaults are a 10-second call deadline, 30-second request deadline, 16 concurrent
requests and a 1 MiB request body. Limits must be finite; excess concurrency returns
503, an expired request returns 504, and the transport rejects oversized bodies with 413.
Timed-out tools return sanitized tool errors. Access logging is disabled by the
local serving helper, and forwarded identity headers are not trusted.

HTTP offloads synchronous capabilities by default so blocking I/O does not stop
other requests. Async capabilities execute on the event loop. Configure the
underlying clients with their own finite I/O timeouts: cancellation cannot stop a
running Python worker thread, and a timed-out write may still complete. Inspect
its outcome before submitting another write. Thread-affine resources need an
application-owned execution strategy; `offload_sync=False` is available for fast
event-loop-safe callables, whose deadlines depend on cooperative yielding. The
host owns resource cleanup and concurrency safety.

`examples/mcp_http.py` serves only `example.text.repeat` using an explicitly
configured `HIDDEN_MOVES_LOCAL_HTTP_TOKEN` of 32–512 printable ASCII characters.
It demonstrates a local request grant; hosted OAuth, delegated GitHub credentials
and per-user catalog isolation require their separate authentication work.

Installed-wheel tests run real loopback initialize/list/call clients in modern
and legacy modes, compare Python/HTTP DTOs, check authorization and request limits,
exercise cancellation and worker offloading, then shut down the ASGI lifespan and
listener. The existing real stdio subprocess checks still run in the same suite.

## Export contract

MCP names retain qualified capability names when they satisfy the protocol's ASCII
name rules. Explicit `tool_names={qualified_name: alias}` mappings handle other
names; invalid or colliding aliases fail before server creation. Exported schemas
are independent copies of neutral definitions.

All successful results use `structuredContent: {"result": value}` with the matching
object output schema and an equivalent JSON text block. This includes object,
scalar, list, and null results. The catalog validates and serializes the underlying
value before wrapping it. Ordinary Python results remain unchanged outside this
adapter.

Behavioral hints map explicitly to MCP annotations, with unknown hints omitted.
They do not authorize calls. The host/application chooses exposure and approval
policy. Invalid arguments and invalid results are tool errors. Capability failures
are tool errors reporting the exception type, without exposing arbitrary exception
contents. Unknown/unexposed tool names are protocol errors. Cancellation propagates.

Expose MCP handles protocol discovery, version negotiation, and connection
lifetime. Hidden Moves owns provider loading, tool selection, argument validation,
and serialization of catalog results.

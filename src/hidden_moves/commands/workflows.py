"""Optional workflow hosts over explicitly loaded and selected capabilities."""

from contextlib import redirect_stdout
from pathlib import Path
import sys

from expose_interface import CommandError, Context, Interface, option

from hidden_moves.adapters import CapabilityCatalog

workflow_commands = Interface("workflow", description="Inspect and execute passive composition documents.")


def _foundation():
    try:
        from function_sequence import load
        from function_sequence.application import execute
        from function_sequence.expressions import MAX_BYTES, canonical
        from function_sequence.workflow import decode_json
        from hidden_moves.adapters.function_sequence import CapabilityResolver
    except ModuleNotFoundError as error:
        if error.name == "function_sequence":
            raise CommandError("Install hidden-moves[composition] for workflow commands.") from None
        raise
    return load, execute, MAX_BYTES, canonical, decode_json, CapabilityResolver


def _write(value, *, error=False):
    canonical = _foundation()[3]
    stream = sys.stderr if error else sys.stdout
    stream.buffer.write((b"\n" if error else b"") + canonical(value) + b"\n")
    stream.buffer.flush()


def _resolver(context, names, version):
    factory = _foundation()[5]
    return factory(CapabilityCatalog(context.obj, names), version=version)


def _inputs(path):
    _, _, maximum, _, decode, _ = _foundation()
    with Path(path).open("rb") as stream:
        value = decode(stream.read(maximum + 1), source=path)
    if type(value) is not dict or set(value) != {"schema", "inputs"} or type(value["schema"]) is not int or value["schema"] != 1 or type(value["inputs"]) is not dict:
        raise ValueError("Inputs require {schema: 1, inputs: {...}}")
    return value["inputs"]


def _selection(function):
    function = option("--select", multiple=True, required=True)(function)
    return option("--resolver-version", required=True)(function)


@workflow_commands.program(name="inspect")
def inspect_document(path: str) -> None:
    """Inspect a passive document without activating a provider."""
    load = _foundation()[0]
    try:
        _write({"schema": 1, "status": "inspected", "workflow": load(path).inspect()})
    except Exception as error:
        _write({"schema": 1, "status": "error", "error": type(error).__name__, "message": str(error)}, error=True)
        raise SystemExit(1) from None


@workflow_commands.program(name="list")
@_selection
def list_operations(context: Context, *, select: list[str], resolver_version: str) -> None:
    """List only the explicitly selected bound operations."""
    try:
        resolver = _resolver(context, select, resolver_version)
        _write({"schema": 1, "status": "listed", "resolver_version": resolver_version,
                "operations": [operation.describe() for operation in resolver.definitions()]})
    except Exception as error:
        _write({"schema": 1, "status": "error", "error": type(error).__name__, "message": str(error)}, error=True)
        raise SystemExit(1) from None


async def _perform(context, path, inputs, select, resolver_version, *, terminal=False, **options):
    load, execute, *_ = _foundation()
    try:
        with redirect_stdout(sys.stderr):
            workflow = load(path)
            resolver = _resolver(context, select, resolver_version)
            values = _inputs(inputs)
            if terminal:
                from function_sequence.terminal import run_terminal
                outcome = await run_terminal(workflow, resolver, resolver_version=resolver_version,
                                             inputs=values, **options)
            else:
                outcome = await execute(workflow, resolver, resolver_version=resolver_version,
                                        inputs=values, **options)
        _write(outcome)
    except Exception as error:
        _write({"schema": 1, "status": "error", "error": type(error).__name__, "message": str(error)}, error=True)
        raise SystemExit(1) from None


@workflow_commands.program(name="run")
@_selection
async def run_document(context: Context, path: str, *, inputs: str, select: list[str], resolver_version: str,
                       checkpoint: str | None = None, pace: str = "auto") -> None:
    """Execute selected capabilities; a new checkpoint enables durable progress."""
    await _perform(context, path, inputs, select, resolver_version, checkpoint=checkpoint, pace=pace)


@workflow_commands.program(name="resume")
@_selection
async def resume_document(context: Context, path: str, *, inputs: str, select: list[str], resolver_version: str,
                          checkpoint: str, pace: str = "auto", retry: bool = False, restart: bool = False) -> None:
    """Resume existing progress; retry/restart explicitly permit repetition."""
    await _perform(context, path, inputs, select, resolver_version, checkpoint=checkpoint, pace=pace,
                   resume=True, retry=retry, restart=restart)


@workflow_commands.program(name="terminal")
@_selection
async def terminal_document(context: Context, path: str, *, inputs: str, select: list[str], resolver_version: str,
                            checkpoint: str) -> None:
    """Open the optional Function Sequence/Carets frontend."""
    await _perform(context, path, inputs, select, resolver_version, checkpoint=checkpoint, terminal=True)

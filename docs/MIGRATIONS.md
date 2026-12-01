# Experimental migration notes

## CLI interface

The source CLI now uses the published `expose-interface` 0.1.x package instead of
Click. This source change is not a new Hidden Moves package release; the initial
0.1.0 release notes describe the earlier dependency.

Both `hidden-moves` and `hm`, plus `python -m hidden_moves`, retain `plugins list`
and `moves list/show/call`. Repeated `--plugin` options remain explicit and scoped
to one invocation. Help and malformed command lines do not load providers.
Strict JSON arguments, bounded stdin, UTF-8 results, stderr diagnostics, async
calls, structured error codes, and exit statuses retain their existing contract.
Help and parser diagnostics use the new framework's formatting.

CLI tests can call `hidden_moves.cli.main(argv)` and capture its streams and
`SystemExit`, or run an installed executable in a subprocess. The former Click
command objects and `click.testing.CliRunner` are no longer used.

## Narrowed 0.1.0 framework

Before the first public package upload, the framework was narrowed to registration,
binding, schema description, discovery, selected catalogs, and their generic CLI.

Removed experimental imports: `hidden_moves.builtins`, `hidden_moves.command_set`,
`hidden_moves.kit`, `hidden_moves.notes`, and `hidden_moves.connectors`, together
with unused `logs`, `palette`, and `presets` prototypes. Their historical source is
available at commit `1e3aade2c7325166c96c490ded17058f3cefce61`.

Replace automatic `builtin_registry()` assembly with `Registry()` or `Moves()` and
explicit registration of application-owned functions. Replace specialized `text`,
`json`, and `cmd` commands with explicitly activated providers and
`moves call NAME --arguments JSON`, or invoke the ordinary library directly.

Both `hidden-moves`/`hm` and `hidden-moves-mcp` start with an empty registry. The
installed text example advertises `example.text.repeat` and target-bound
`example.text.prefix`. The latter can be inspected without a target; an application
host supplies a string target before selecting it for invocation. No automatic
credential or target injection was added.


## Composition consolidation in 0.2.0

Function Sequence owns native sequences, pipelines, passive workflows and durable execution. Use `hidden_moves.adapters.function_sequence.CapabilityResolver` for an explicitly selected catalog, and `learn_composite`/`as_move` for explicitly bound composite exposure. `hm workflow` hosts the shared workflow API using the existing root `--plugin` selection. Hidden Moves MoveSet remains a reusable capability group.

No moveset, scriptty or func_seq import compatibility is provided. Their useful implementation, behavior tests and examples move into the canonical foundations; the old public repositories/projects are retired after verified Hypnosis adoption. Other consumers adopt the new line separately. See [composition](COMPOSITION.md).

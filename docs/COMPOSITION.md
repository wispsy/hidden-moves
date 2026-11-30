# Computational composition

Install the optional `hidden-moves[composition]` profile to resolve a selected catalog for Function Sequence. The core capability registry remains independently useful and does not import composition during discovery or ordinary use.

```python
from function_sequence import Input, Pipeline, Ref, Step
from hidden_moves.adapters.function_sequence import CapabilityResolver

resolver = CapabilityResolver(selected_catalog, version="text-v1")
definition = Pipeline("process", version="1", steps=(
    Step("clean", "text.normalize", {"text": Input("text")}),
), outputs={"text": Ref("clean")})
bound = definition.bind(resolver, resolver_version="text-v1")
result = bound.run({"text": " Hello WORLD "})
```

The application creates and selects the catalog first. Resolution never discovers or activates providers, broadens the selected names, supplies a target or owns an event loop. Catalog callables and definitions are snapshots; configured target state remains application-owned. Change the explicit resolver version when behavior, defaults, credentials/resources or relevant configuration changes, then bind a fresh definition.

Input/result schemas, typed model conversion, async flags and behavioral hints pass through the adapter. Function Sequence performs mapping/preflight and the shared lifecycle; Hidden Moves owns catalog validation and typed invocation. Descriptions contain contracts and annotations, with no target values or credentials.

## Expose a bound composition

```python
from hidden_moves.adapters.function_sequence import learn_composite

learn_composite(moves, bound, name="text.process", input_schema=input_contract,
                output_schema=output_contract)
selected = CapabilityCatalog(moves, ["text.process"])
```

Both contracts are explicit. Binding already fixes the selected underlying operations; registration does not acquire new authority or expose their names through the outer catalog. Calls allocate fresh execution state. A composite can become an operation in another pipeline through the same resolver. Native Function Sequence composites also work without Hidden Moves via `bound.as_operation(...)`.

Nested composites initially form one parent recovery boundary. If an inner effect becomes uncertain, normal parent resume refuses to replay it; explicit retry can repeat earlier inner effects. A shared execution scope bounds descendant operation calls and nesting. Behavioral hints aggregate conservatively; idempotence is not inferred from individually idempotent children. Targets, credentials and literal arguments are omitted from composite metadata.

## Selected-provider workflow commands

Use the existing root provider option and explicitly select every exposed operation:

```sh
hm workflow inspect workflow.json
hm --plugin example-text workflow run workflow.json --inputs inputs.json --select example.text.repeat --resolver-version text-v1
hm --plugin example-text workflow resume workflow.json --inputs inputs.json --select example.text.repeat --resolver-version text-v1 --checkpoint progress.json
```

`workflow list` reports only selected operation contracts. A new run can add `--checkpoint progress.json --pace function`; resume keeps the same document, inputs, selection and resolver version. Call errors end with a schema-1 JSON stderr record; outcomes are bounded UTF-8 JSON stdout. Root command usage/provider errors retain the ordinary CLI contract. Inspection needs no provider activation. `workflow terminal` additionally needs `function-sequence[terminal]` on Python 3.14+ and a supported terminal.

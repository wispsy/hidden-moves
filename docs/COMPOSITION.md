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

"""Optional explicit integration with the independent composition foundation."""

from dataclasses import dataclass

from function_sequence import BoundPipeline, NativeResolver, Operation
from function_sequence.operations import schema_json

from hidden_moves import MoveAnnotations, Moves, MoveSpec
from hidden_moves.adapters import CapabilityCatalog


@dataclass(frozen=True, init=False)
class CapabilityOperation(Operation):
    annotations: MoveAnnotations

    def __init__(self, catalog, name, version):
        definition = catalog.describe(name)

        def invoke(**arguments):
            return catalog.invoke(name, arguments)

        super().__init__(name, invoke, version=version,
                         input_schema=schema_json(definition.input_schema),
                         output_schema=schema_json(definition.output_schema),
                         is_async=definition.is_async,
                         serializer=lambda result: catalog.serialize_result(name, result))
        object.__setattr__(self, "annotations", definition.annotations)

    def describe(self):
        description = super().describe()
        if hasattr(self, "annotations"):
            description["annotations"] = self.annotations.to_dict()
        return description


class CapabilityResolver(NativeResolver):
    """Snapshot only the operations already selected and bound in a catalog."""

    def __init__(self, catalog, *, version):
        if not isinstance(catalog, CapabilityCatalog):
            raise TypeError("Supply an explicitly selected CapabilityCatalog")
        super().__init__({definition.name: CapabilityOperation(catalog, definition.name, version)
                          for definition in catalog.definitions()}, version=version)


def _annotations(bound):
    hints = [getattr(operation, "annotations", MoveAnnotations()) for operation in bound.resolver.definitions()]
    def aggregate(name, positive):
        values = [getattr(hint, name) for hint in hints]
        if positive in values:
            return positive
        if all(value is (not positive) for value in values):
            return not positive
        return None
    return MoveAnnotations(read_only=aggregate("read_only", False),
                           destructive=aggregate("destructive", True),
                           external=aggregate("external", True))


def as_move(bound, *, name, input_schema, output_schema, description=None):
    """Describe an explicitly bound composition as an ordinary capability.

    Binding is application authority: it fixes every underlying selected
    operation. Nested execution is atomic at the parent recovery boundary.
    Idempotence is not inferred from individual child hints.
    """
    if not isinstance(bound, BoundPipeline):
        raise TypeError("Bind a Pipeline or Workflow explicitly before exposure")
    if type(name) is not str or not name:
        raise TypeError("Supply a qualified capability name")
    namespace, separator, local = name.rpartition(".")
    if not separator:
        namespace, local = "", name
    contract = bound.as_operation(input_schema=input_schema, output_schema=output_schema)

    def invoke(**arguments):
        inputs = contract.validate(arguments)
        return contract.serialize_result(bound.run(inputs).outputs)

    async def ainvoke(**arguments):
        inputs = contract.validate(arguments)
        return contract.serialize_result((await bound.arun(inputs)).outputs)

    return MoveSpec(name=local, namespace=namespace or None,
                    func=ainvoke if contract.is_async else invoke,
                    description=description or f"Execute the bound {bound.definition.name} composition.",
                    input_schema=schema_json(contract.input_schema),
                    output_schema=schema_json(contract.output_schema),
                    annotations=_annotations(bound),
                    metadata={"composition": {"name": bound.definition.name,
                              "version": bound.definition.version,
                              "fingerprint": bound.fingerprint,
                              "operations": [operation.name for operation in bound.resolver.definitions()],
                              "recovery_boundary": "atomic"}})


def learn_composite(moves, bound, *, replace=False, **options):
    """Register the explicit adapter without broadening any selected catalog."""
    if not isinstance(moves, Moves):
        raise TypeError("Supply a Moves container")
    return moves.registry.register(as_move(bound, **options), replace=replace)

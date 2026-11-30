"""Optional explicit integration with the independent composition foundation."""

from dataclasses import dataclass

from function_sequence import NativeResolver, Operation
from function_sequence.operations import schema_json

from hidden_moves import MoveAnnotations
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

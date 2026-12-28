"""Import Linter contract for domain packages under argus_server.modules."""

from grimp import ImportGraph
from importlinter import Contract, ContractCheck, output

DOMAIN_PREFIX = "argus_server.modules."


class ServerModules(Contract):
    def check(
        self, graph: ImportGraph, verbose: bool, **kwargs: object
    ) -> ContractCheck:
        violations: list[str] = []
        for importer in sorted(graph.modules):
            source_domain = (
                importer.removeprefix(DOMAIN_PREFIX).partition(".")[0]
                if importer.startswith(DOMAIN_PREFIX)
                else None
            )
            for imported in sorted(graph.find_modules_directly_imported_by(importer)):
                if not imported.startswith(DOMAIN_PREFIX):
                    continue
                domain, _, layer_path = imported.removeprefix(DOMAIN_PREFIX).partition(
                    "."
                )
                if source_domain == domain:
                    continue
                layer = layer_path.partition(".")[0]
                private_layer = source_domain is not None and layer != "service"
                if layer == "repository" or private_layer:
                    for detail in graph.get_import_details(
                        importer=importer, imported=imported
                    ):
                        violations.append(
                            f"{importer}:{detail['line_number']} -> {imported}"
                        )

        return ContractCheck(kept=not violations, metadata={"violations": violations})

    def render_broken_contract(self, check: ContractCheck) -> None:
        for violation in check.metadata["violations"]:
            output.print_error(violation)

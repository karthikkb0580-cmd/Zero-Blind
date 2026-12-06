from dataclasses import replace
from collections.abc import Mapping

from zeroblind.oracle.models import FactStatus, ProjectFact


IMPLICATIONS = (
    ("public_api", "network_service"),
    ("sql_database", "persistent_data"),
    ("user_accounts", "authentication")
)


class InferenceEngine:
    def infer(
        self,
        facts: Mapping[str, ProjectFact]
    ) -> dict[str, ProjectFact]:
        resolved = dict(facts)

        for _ in range(len(IMPLICATIONS) + 1):
            changed = False

            for source_name, target_name in IMPLICATIONS:
                source = resolved.get(source_name)
                target = resolved.get(target_name)

                if source is None or target is None:
                    continue

                if source.value is not True:
                    continue

                if target.status != FactStatus.UNKNOWN:
                    continue

                if target.source != "Insufficient evidence":
                    continue

                resolved[target_name] = ProjectFact(
                    name=target_name,
                    value=True,
                    status=FactStatus.ASSUMED,
                    source=f"Possible implication of {source_name}"
                )

                changed = True

            if not changed:
                break

        public_api = resolved.get("public_api")
        network_service = resolved.get("network_service")

        if (
            public_api is not None
            and network_service is not None
            and public_api.value is True
            and network_service.value is False
        ):
            marker = "conflicts with public API network requirement"

            if marker not in network_service.source:
                resolved["network_service"] = replace(
                    network_service,
                    source=f"{network_service.source}; {marker}"
                )

        return resolved
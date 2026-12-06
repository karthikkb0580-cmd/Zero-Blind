import json
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator

from zeroblind.oracle.models import EngineeringRule


class KnowledgeRegistryError(ValueError):
    pass


class KnowledgeRegistry:
    def __init__(
        self,
        path: str | Path | None = None
    ) -> None:
        package = files("zeroblind.oracle")

        source = (
            Path(path)
            if path is not None
            else package.joinpath("knowledge.json")
        )

        schema_source = package.joinpath(
            "knowledge.schema.json"
        )

        try:
            schema = json.loads(
                schema_source.read_text(encoding="utf-8")
            )

            data = json.loads(
                source.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeError, ValueError) as exc:
            raise KnowledgeRegistryError(
                f"Unable to load knowledge registry: {exc}"
            ) from exc

        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)

        errors = sorted(
            validator.iter_errors(data),
            key=lambda error: error.json_path
        )

        if errors:
            details = "; ".join(
                f"{error.json_path}: {error.message}"
                for error in errors
            )

            raise KnowledgeRegistryError(details)

        self._rules: dict[str, EngineeringRule] = {}

        for item in data["rules"]:
            rule = EngineeringRule.from_dict(item)

            if rule.id in self._rules:
                raise KnowledgeRegistryError(
                    f"Duplicate engineering rule: {rule.id}"
                )

            self._rules[rule.id] = rule

    def list_rules(self) -> tuple[EngineeringRule, ...]:
        return tuple(self._rules.values())

    def get(self, rule_id: str) -> EngineeringRule:
        try:
            return self._rules[rule_id]
        except KeyError as exc:
            raise KnowledgeRegistryError(
                f"Unknown engineering rule: {rule_id}"
            ) from exc

    def find_by_domain(
        self,
        domain: str
    ) -> tuple[EngineeringRule, ...]:
        normalized = domain.strip().casefold()

        return tuple(
            rule
            for rule in self._rules.values()
            if rule.domain.casefold() == normalized
        )

    def find_by_specialist(
        self,
        specialist: str
    ) -> tuple[EngineeringRule, ...]:
        normalized = specialist.strip().casefold()

        return tuple(
            rule
            for rule in self._rules.values()
            if rule.specialist.casefold() == normalized
        )

    def find_by_feature(
        self,
        feature: str
    ) -> tuple[EngineeringRule, ...]:
        normalized = feature.strip().casefold()

        return tuple(
            rule
            for rule in self._rules.values()
            if any(
                condition.feature == normalized
                for condition in rule.conditions
            )
        )

    def domains(self) -> tuple[str, ...]:
        return tuple(
            sorted({
                rule.domain
                for rule in self._rules.values()
            })
        )

    def features(self) -> tuple[str, ...]:
        return tuple(
            sorted({
                condition.feature
                for rule in self._rules.values()
                for condition in rule.conditions
            })
        )

    def __len__(self) -> int:
        return len(self._rules)
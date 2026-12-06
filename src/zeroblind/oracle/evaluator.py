from collections.abc import Mapping
from dataclasses import dataclass

from zeroblind.oracle.models import (
    Applicability,
    EngineeringRule,
    FactStatus,
    ProjectFact
)

from zeroblind.oracle.registry import KnowledgeRegistry


@dataclass(frozen=True, slots=True)
class RuleEvaluation:
    rule: EngineeringRule
    applicability: Applicability
    matched_features: tuple[str, ...]
    contradicted_features: tuple[str, ...]
    unresolved_features: tuple[str, ...]
    assumed_matches: tuple[str, ...]

    @property
    def provisional(self) -> bool:
        return (
            self.applicability == Applicability.UNKNOWN
            and bool(self.assumed_matches)
            and set(self.unresolved_features)
            == set(self.assumed_matches)
        )

    @property
    def candidate(self) -> bool:
        return (
            self.applicability != Applicability.NOT_APPLICABLE
            and bool(
                self.matched_features or self.assumed_matches
            )
        )

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule.id,
            "title": self.rule.title,
            "domain": self.rule.domain,
            "risk": self.rule.risk,
            "specialist": self.rule.specialist,
            "applicability": self.applicability.value,
            "candidate": self.candidate,
            "provisional": self.provisional,
            "matched_features": list(
                self.matched_features
            ),
            "contradicted_features": list(
                self.contradicted_features
            ),
            "unresolved_features": list(
                self.unresolved_features
            ),
            "assumed_matches": list(
                self.assumed_matches
            ),
            "explanation": self.rule.explanation,
            "question": self.rule.question,
            "recommendation": self.rule.recommendation,
            "controls": list(self.rule.controls),
            "verification": list(
                self.rule.verification
            ),
            "residual_risk": self.rule.residual_risk
        }


class RuleEvaluator:
    def __init__(
        self,
        registry: KnowledgeRegistry | None = None
    ) -> None:
        self.registry = (
            registry if registry is not None
            else KnowledgeRegistry()
        )

    def evaluate(
        self,
        rule: EngineeringRule,
        facts: Mapping[str, ProjectFact]
    ) -> RuleEvaluation:
        self._validate_facts(facts)

        return self._evaluate_rule(rule, facts)

    def _evaluate_rule(
        self,
        rule: EngineeringRule,
        facts: Mapping[str, ProjectFact]
    ) -> RuleEvaluation:
        matched = []
        contradicted = []
        unresolved = []
        assumed = []

        for condition in rule.conditions:
            fact = facts.get(condition.feature)

            if fact is None:
                unresolved.append(condition.feature)
                continue

            if fact.status == FactStatus.UNKNOWN:
                unresolved.append(condition.feature)
                continue

            if fact.status == FactStatus.ASSUMED:
                unresolved.append(condition.feature)

                if fact.value == condition.expected:
                    assumed.append(condition.feature)

                continue

            if fact.value == condition.expected:
                matched.append(condition.feature)
            else:
                contradicted.append(condition.feature)

        if contradicted:
            applicability = Applicability.NOT_APPLICABLE

        elif unresolved:
            applicability = Applicability.UNKNOWN

        else:
            applicability = Applicability.APPLICABLE

        return RuleEvaluation(
            rule=rule,
            applicability=applicability,
            matched_features=tuple(matched),
            contradicted_features=tuple(contradicted),
            unresolved_features=tuple(unresolved),
            assumed_matches=tuple(assumed)
        )

    def evaluate_all(
        self,
        facts: Mapping[str, ProjectFact]
    ) -> tuple[RuleEvaluation, ...]:
        self._validate_facts(facts)

        return tuple(
            self._evaluate_rule(rule, facts)
            for rule in self.registry.list_rules()
        )

    def applicable_rules(
        self,
        facts: Mapping[str, ProjectFact]
    ) -> tuple[RuleEvaluation, ...]:
        return tuple(
            result
            for result in self.evaluate_all(facts)
            if result.applicability
            == Applicability.APPLICABLE
        )

    def candidate_rules(
        self,
        facts: Mapping[str, ProjectFact]
    ) -> tuple[RuleEvaluation, ...]:
        return tuple(
            result
            for result in self.evaluate_all(facts)
            if result.candidate
        )

    def unknown_rules(
        self,
        facts: Mapping[str, ProjectFact]
    ) -> tuple[RuleEvaluation, ...]:
        return tuple(
            result
            for result in self.evaluate_all(facts)
            if result.applicability
            == Applicability.UNKNOWN
        )

    def _validate_facts(
        self,
        facts: Mapping[str, ProjectFact]
    ) -> None:
        if not isinstance(facts, Mapping):
            raise TypeError(
                "Project facts must be a mapping"
            )

        known_features = set(self.registry.features())

        for feature, fact in facts.items():
            if feature not in known_features:
                raise ValueError(
                    f"Unknown project feature: {feature}"
                )

            if not isinstance(fact, ProjectFact):
                raise TypeError(
                    f"Invalid project fact: {feature}"
                )

            if fact.name != feature:
                raise ValueError(
                    f"Project fact name mismatch: {feature}"
                )

            if not isinstance(fact.status, FactStatus):
                raise ValueError(
                    f"Invalid fact status: {feature}"
                )

            if fact.status == FactStatus.UNKNOWN:
                if fact.value is not None:
                    raise ValueError(
                        f"Unknown fact must have no value: {feature}"
                    )

            elif type(fact.value) is not bool:
                raise ValueError(
                    f"Known fact must have a boolean value: {feature}"
                )
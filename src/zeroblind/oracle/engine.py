from collections.abc import Mapping

from zeroblind.oracle.models import Applicability
from zeroblind.oracle.registry import KnowledgeRegistry
from zeroblind.oracle.detector import FeatureDetector
from zeroblind.oracle.evaluator import RuleEvaluator
from zeroblind.oracle.risk import RiskEngine, RISK_SCORES
from zeroblind.oracle.questions import QuestionEngine


class DiscoveryEngine:
    def __init__(
        self,
        registry: KnowledgeRegistry | None = None
    ) -> None:
        self.registry = (
            registry if registry is not None
            else KnowledgeRegistry()
        )

        self.detector = FeatureDetector(self.registry)
        self.evaluator = RuleEvaluator(self.registry)
        self.risk_engine = RiskEngine()
        self.question_engine = QuestionEngine()

    def _validate_decisions(
        self,
        decisions: Mapping[str, str]
    ) -> None:
        if not isinstance(decisions, Mapping):
            raise TypeError("Decisions must be a mapping")

        for rule_id, answer in decisions.items():
            self.registry.get(rule_id)

            if not isinstance(answer, str) or not answer.strip():
                raise ValueError(
                    f"Decision must contain an answer: {rule_id}"
                )

    def _highest_risk(
        self,
        levels: list[str]
    ) -> str:
        return max(
            levels,
            key=lambda level: RISK_SCORES[level],
            default="unknown"
        )

    def discover(
        self,
        description: str,
        confirmed: Mapping[str, bool] | None = None,
        decisions: Mapping[str, str] | None = None
    ) -> dict:
        decisions = (
            decisions if decisions is not None else {}
        )

        self._validate_decisions(decisions)

        facts = self.detector.detect(
            description,
            confirmed=confirmed
        )

        evaluations = self.evaluator.evaluate_all(facts)

        risks = {
            result.rule.id: self.risk_engine.assess(
                result, facts
            )
            for result in evaluations
        }

        questions = self.question_engine.generate(
            evaluations,
            facts,
            risks,
            decisions
        )

        applicable = []
        potential = []
        not_applicable = []
        unassessed = []

        for result in evaluations:
            rule_id = result.rule.id

            if result.applicability == Applicability.APPLICABLE:
                applicable.append(rule_id)

            elif result.applicability == Applicability.NOT_APPLICABLE:
                not_applicable.append(rule_id)

            elif self.question_engine.relevant(result, facts):
                potential.append(rule_id)

            else:
                unassessed.append(rule_id)

        contradictions = [
            {
                "feature": fact.name,
                "status": fact.status.value,
                "source": fact.source
            }
            for fact in facts.values()
            if (
                fact.source == "Conflicting textual evidence"
                or fact.source.startswith(
                    "Explicit user confirmation; conflicts with"
                )
                or fact.source.endswith(
                    "; conflicts with public API network requirement"
                )
            )
        ]

        rules = []

        for result in evaluations:
            data = result.to_dict()

            data["risk_assessment"] = risks[
                result.rule.id
            ].to_dict()

            data["decision"] = decisions.get(result.rule.id)
            data["verification_status"] = "not_verified"

            rules.append(data)

        question_data = [
            question.to_dict()
            for question in questions
        ]

        return {
            "schema_version": 1,
            "facts": {
                name: {
                    "value": fact.value,
                    "status": fact.status.value,
                    "source": fact.source
                }
                for name, fact in facts.items()
            },
            "risk_summary": {
                "highest_applicable_risk": self._highest_risk([
                    risks[rule_id].contextual
                    for rule_id in applicable
                ]),
                "highest_potential_risk": self._highest_risk([
                    risks[rule_id].contextual
                    for rule_id in potential
                ]),
                "applicable_rules": len(applicable),
                "potential_rules": len(potential),
                "not_applicable_rules": len(not_applicable),
                "unassessed_rules": len(unassessed),
                "contradictions": len(contradictions)
            },
            "applicable_rule_ids": sorted(applicable),
            "potential_rule_ids": sorted(potential),
            "not_applicable_rule_ids": sorted(not_applicable),
            "unassessed_rule_ids": sorted(unassessed),
            "contradictions": contradictions,
            "rules": rules,
            "questions": question_data,
            "next_question": (
                question_data[0] if question_data else None
            ),
            "decisions": dict(decisions),
            "discovery_complete": (
                not questions
                and not contradictions
                and not potential
                and not unassessed
            )
        }
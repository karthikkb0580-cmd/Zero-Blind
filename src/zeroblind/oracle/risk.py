from dataclasses import dataclass, asdict
from collections.abc import Mapping

from zeroblind.oracle.models import FactStatus, ProjectFact
from zeroblind.oracle.evaluator import RuleEvaluation


RISK_SCORES = {
    "unknown": 0,
    "low": 1,
    "moderate": 2,
    "high": 3,
    "critical": 4
}


@dataclass(frozen=True, slots=True)
class RiskAssessment:
    rule_id: str
    baseline: str
    contextual: str
    score: int
    reason: str

    def to_dict(self) -> dict:
        return asdict(self)


class RiskEngine:
    def _confirmed_true(
        self,
        facts: Mapping[str, ProjectFact],
        name: str
    ) -> bool:
        fact = facts.get(name)

        return (
            fact is not None
            and fact.status == FactStatus.CONFIRMED
            and fact.value is True
        )

    def assess(
        self,
        evaluation: RuleEvaluation,
        facts: Mapping[str, ProjectFact]
    ) -> RiskAssessment:
        rule = evaluation.rule

        baseline = rule.risk
        contextual = baseline
        reason = "Knowledge registry baseline"

        production = self._confirmed_true(
            facts,
            "production_deployment"
        )

        if (
            production
            and baseline == "moderate"
            and rule.id in {"API-001", "PERF-001"}
        ):
            contextual = "high"
            reason = (
                "Confirmed production deployment increases "
                "the potential impact of service disruption"
            )

        return RiskAssessment(
            rule_id=rule.id,
            baseline=baseline,
            contextual=contextual,
            score=RISK_SCORES[contextual],
            reason=reason
        )
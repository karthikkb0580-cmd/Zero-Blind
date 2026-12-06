from collections.abc import Mapping, Iterable
from dataclasses import dataclass, asdict

from zeroblind.oracle.models import (
    Applicability,
    FactStatus,
    ProjectFact
)

from zeroblind.oracle.evaluator import RuleEvaluation
from zeroblind.oracle.risk import RiskAssessment


FEATURE_QUESTIONS = {
    "authentication": "Will users need to authenticate?",
    "user_accounts": "Will the application support individual user accounts?",
    "user_owned_data": "Will users have private data that other users must not access?",
    "sql_database": "Will the application use a relational SQL database?",
    "untrusted_input": "Will the application accept input from users or external systems?",
    "persistent_data": "Does application data need to survive restarts?",
    "data_loss_unacceptable": "Would losing stored application data cause significant harm?",
    "backups": "Will the application maintain data backups?",
    "multi_step_database_writes": "Are there operations that update multiple related records?",
    "production_deployment": "Will this application be deployed for real-world use?",
    "network_service": "Will the application expose a network-accessible service?",
    "public_api": "Will any API endpoints be accessible to external clients?",
    "payments": "Will the application process payment transactions?",
    "user_interface": "Will the application have a user-facing interface?",
    "llm_application": "Will the application use a large language model?",
    "untrusted_content": "Will the AI process content from users or external sources?"
}


@dataclass(frozen=True, slots=True)
class DiscoveryQuestion:
    id: str
    kind: str
    text: str
    why: str
    risk: str
    priority: int
    feature: str | None
    related_rules: tuple[str, ...]

    def to_dict(self) -> dict:
        result = asdict(self)
        result["related_rules"] = list(self.related_rules)
        return result


class QuestionEngine:
    def relevant(
        self,
        result: RuleEvaluation,
        facts: Mapping[str, ProjectFact]
    ) -> bool:
        if result.applicability == Applicability.NOT_APPLICABLE:
            return False

        if result.candidate:
            return True

        for feature in result.unresolved_features:
            fact = facts.get(feature)

            if fact is None:
                continue

            if fact.source in {
                "Conflicting textual evidence",
                "Uncertain textual evidence"
            }:
                return True

        return False

    def generate(
        self,
        evaluations: Iterable[RuleEvaluation],
        facts: Mapping[str, ProjectFact],
        risks: Mapping[str, RiskAssessment],
        decisions: Mapping[str, str] | None = None
    ) -> tuple[DiscoveryQuestion, ...]:
        decisions = decisions if decisions is not None else {}

        grouped = {}
        questions = []

        for result in evaluations:
            if not self.relevant(result, facts):
                continue

            rule = result.rule
            risk = risks[rule.id]

            if result.applicability == Applicability.APPLICABLE:
                if rule.id in decisions:
                    continue

                questions.append(
                    DiscoveryQuestion(
                        id=f"design:{rule.id}",
                        kind="design",
                        text=rule.question,
                        why=rule.explanation,
                        risk=risk.contextual,
                        priority=risk.score,
                        feature=None,
                        related_rules=(rule.id,)
                    )
                )

                continue

            unresolved = set(result.unresolved_features)

            feature = next(
                (
                    condition.feature
                    for condition in rule.conditions
                    if condition.feature in unresolved
                ),
                None
            )

            if feature is not None:
                grouped.setdefault(feature, []).append(
                    (result, risk)
                )

        for feature, items in grouped.items():
            highest = max(
                items,
                key=lambda item: item[1].score
            )[1]

            related_rules = tuple(sorted({
                item[0].rule.id
                for item in items
            }))

            fact = facts.get(feature)

            conflict = (
                fact is not None
                and fact.source == "Conflicting textual evidence"
            )

            text = FEATURE_QUESTIONS.get(
                feature,
                f"Does the application require {feature.replace('_', ' ')}?"
            )

            if conflict:
                text = (
                    "Your requirements contain conflicting "
                    f"information. Please confirm: {text}"
                )

            reasons = tuple(dict.fromkeys(
                item[0].rule.explanation
                for item in items
            ))

            questions.append(
                DiscoveryQuestion(
                    id=f"feature:{feature}",
                    kind="confirmation",
                    text=text,
                    why=" ".join(reasons),
                    risk=highest.contextual,
                    priority=highest.score,
                    feature=feature,
                    related_rules=related_rules
                )
            )

        if (
            not questions
            and all(
                fact.status == FactStatus.UNKNOWN
                for fact in facts.values()
            )
        ):
            questions.append(
                DiscoveryQuestion(
                    id="scope:project",
                    kind="scope",
                    text=(
                        "What will the application do, "
                        "who will use it and what data will it handle?"
                    ),
                    why=(
                        "Project scope is needed before selecting "
                        "relevant engineering requirements."
                    ),
                    risk="unknown",
                    priority=0,
                    feature=None,
                    related_rules=()
                )
            )

        return tuple(sorted(
            questions,
            key=lambda question: (
                -question.priority,
                question.kind != "confirmation",
                -len(question.related_rules),
                question.id
            )
        ))
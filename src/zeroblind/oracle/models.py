from dataclasses import dataclass
from enum import StrEnum


class Applicability(StrEnum):
    APPLICABLE = "applicable"
    NOT_APPLICABLE = "not_applicable"
    UNKNOWN = "unknown"


class FactStatus(StrEnum):
    CONFIRMED = "confirmed"
    ASSUMED = "assumed"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ProjectFact:
    name: str
    value: bool | None
    status: FactStatus
    source: str = ""


@dataclass(frozen=True, slots=True)
class EngineeringCondition:
    feature: str
    expected: bool


@dataclass(frozen=True, slots=True)
class EngineeringRule:
    id: str
    title: str
    domain: str
    risk: str
    specialist: str
    conditions: tuple[EngineeringCondition, ...]
    explanation: str
    question: str
    recommendation: str
    controls: tuple[str, ...]
    verification: tuple[str, ...]
    residual_risk: str

    @classmethod
    def from_dict(cls, data: dict) -> "EngineeringRule":
        return cls(
            id=data["id"],
            title=data["title"],
            domain=data["domain"],
            risk=data["risk"],
            specialist=data["specialist"],
            conditions=tuple(
                EngineeringCondition(
                    feature=feature,
                    expected=expected
                )
                for feature, expected in data["when"].items()
            ),
            explanation=data["explanation"],
            question=data["question"],
            recommendation=data["recommendation"],
            controls=tuple(data["controls"]),
            verification=tuple(data["verification"]),
            residual_risk=data["residual_risk"]
        )
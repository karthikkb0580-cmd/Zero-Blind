from dataclasses import dataclass

from zeroblind.core.registry import SkillRegistry
from zeroblind.models.enums import Mode, RiskLevel, Specialist


@dataclass(frozen=True, slots=True)
class RouteDecision:
    specialist: str
    name: str
    status: str
    reasons: tuple[str, ...]


class SkillRouter:
    def __init__(
        self,
        registry: SkillRegistry | None = None
    ) -> None:
        self.registry = registry or SkillRegistry()

    def route(
        self,
        mode: Mode,
        domains: tuple[str, ...] = (),
        risk: RiskLevel = RiskLevel.UNKNOWN,
        teaching: bool = True
    ) -> tuple[RouteDecision, ...]:

        selected: dict[Specialist, list[str]] = {}

        def add(specialist: Specialist, reason: str) -> None:
            reasons = selected.setdefault(specialist, [])

            if reason not in reasons:
                reasons.append(reason)

        for module in self.registry.find_by_mode(mode):
            add(module.id, f"Operating mode: {mode.value}")

        for domain in domains:
            matches = self.registry.find_by_domain(domain)

            if not matches:
                raise ValueError(f"Unknown domain: {domain}")

            for module in matches:
                add(module.id, f"Requested domain: {domain}")

        if risk in {RiskLevel.HIGH, RiskLevel.CRITICAL}:
            add(
                Specialist.ORACLE,
                "High-risk requirements discovery"
            )

            add(
                Specialist.SENTINEL,
                "High-risk security review"
            )

            add(
                Specialist.GUARDIAN,
                "High-risk verification requirements"
            )

        if teaching:
            add(
                Specialist.MENTOR,
                "Contextual engineering education"
            )

        return tuple(
            RouteDecision(
                specialist=specialist.value,
                name=self.registry.get(specialist).name,
                status=self.registry.get(specialist).status,
                reasons=tuple(reasons)
            )
            for specialist, reasons in selected.items()
        )
import pytest

from zeroblind.core.router import SkillRouter
from zeroblind.models.enums import Mode, RiskLevel


def identifiers(result):
    return {
        decision.specialist
        for decision in result
    }


def test_frontend_routing():
    router = SkillRouter()

    result = router.route(
        mode=Mode.DESIGN,
        domains=("frontend",)
    )

    selected = identifiers(result)

    assert "vision" in selected
    assert "mentor" in selected
    assert "vault" not in selected


def test_database_routing():
    router = SkillRouter()

    result = router.route(
        mode=Mode.TEACH,
        domains=("database",)
    )

    assert "vault" in identifiers(result)


def test_high_risk_routing():
    router = SkillRouter()

    result = router.route(
        mode=Mode.DESIGN,
        risk=RiskLevel.HIGH
    )

    selected = identifiers(result)

    assert "oracle" in selected
    assert "sentinel" in selected
    assert "guardian" in selected


def test_no_duplicate_specialists():
    router = SkillRouter()

    result = router.route(
        mode=Mode.DESIGN,
        domains=("frontend", "ui", "ux")
    )

    assert len(result) == len(identifiers(result))


def test_unknown_domain_rejected():
    router = SkillRouter()

    with pytest.raises(ValueError):
        router.route(
            mode=Mode.BUILD,
            domains=("unknown",)
        )


def test_disable_automatic_teaching():
    router = SkillRouter()

    result = router.route(
        mode=Mode.BUILD,
        teaching=False
    )

    assert "mentor" not in identifiers(result)
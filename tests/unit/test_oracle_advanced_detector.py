import pytest

from zeroblind.oracle import (
    FeatureDetector,
    FactStatus
)


@pytest.mark.parametrize(
    "description,feature,value",
    [
        ("Website without payments", "user_interface", True),
        ("Website without payments", "payments", False),
        ("No payments or login", "authentication", False),
        ("No PostgreSQL. Use MySQL.", "sql_database", None),
        ("Without payments, use PostgreSQL", "sql_database", True),
        ("Payments are optional", "payments", None),
        ("Payments are not required", "payments", None),
        ("No data loss is acceptable", "data_loss_unacceptable", True),
        ("If we use PostgreSQL, we need backups", "backups", None),
        ("Not only payments but also login", "payments", True),
        ("Not only payments but also login", "authentication", True),
        ("Maybe no payments", "payments", None),
        ("Do not use Stripe", "payments", None),
        ("No backups. Add backups.", "backups", None),
        ("No payments and add login", "authentication", True),
        ("We might use PostgreSQL", "sql_database", None)
    ]
)
def test_contextual_detection(
    description,
    feature,
    value
):
    facts = FeatureDetector().detect(description)

    assert facts[feature].value is value

    expected_status = (
        FactStatus.UNKNOWN
        if value is None
        else FactStatus.ASSUMED
    )

    assert facts[feature].status == expected_status


def test_public_api_infers_network_service():
    facts = FeatureDetector().detect(
        "",
        confirmed={"public_api": True}
    )

    assert facts["network_service"].value is True

    assert (
        facts["network_service"].status
        == FactStatus.ASSUMED
    )

    assert "implication" in facts["network_service"].source


def test_inference_preserves_confirmation():
    facts = FeatureDetector().detect(
        "",
        confirmed={
            "sql_database": True,
            "persistent_data": False
        }
    )

    assert facts["persistent_data"].value is False

    assert (
        facts["persistent_data"].status
        == FactStatus.CONFIRMED
    )


def test_network_requirement_conflict():
    facts = FeatureDetector().detect(
        "",
        confirmed={
            "public_api": True,
            "network_service": False
        }
    )

    assert "conflicts with" in facts["network_service"].source
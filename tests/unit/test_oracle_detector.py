import pytest

from zeroblind.oracle import (
    FactStatus,
    FeatureDetector
)


def test_detect_sql_database():
    facts = FeatureDetector().detect(
        "Build an application using PostgreSQL"
    )

    assert facts["sql_database"].value is True
    assert facts["sql_database"].status == FactStatus.ASSUMED


def test_detect_authentication():
    facts = FeatureDetector().detect(
        "Create a website with login"
    )

    assert facts["authentication"].value is True


def test_detect_multiple_features():
    facts = FeatureDetector().detect(
        "Build a React website using PostgreSQL "
        "with online payments and login"
    )

    assert facts["authentication"].value is True
    assert facts["sql_database"].value is True
    assert facts["payments"].value is True
    assert facts["user_interface"].value is True


def test_missing_feature_is_unknown():
    facts = FeatureDetector().detect(
        "Create a static landing page"
    )

    assert facts["payments"].value is None
    assert facts["payments"].status == FactStatus.UNKNOWN


def test_negative_feature_detection():
    facts = FeatureDetector().detect(
        "Build a website without payments"
    )

    assert facts["payments"].value is False
    assert facts["payments"].status == FactStatus.ASSUMED


def test_uncertain_feature():
    facts = FeatureDetector().detect(
        "Maybe add payments"
    )

    assert facts["payments"].value is None
    assert facts["payments"].status == FactStatus.UNKNOWN


def test_confirmed_fact_overrides_inference():
    facts = FeatureDetector().detect(
        "Build an application with payments",
        confirmed={"payments": False}
    )

    assert facts["payments"].value is False
    assert facts["payments"].status == FactStatus.CONFIRMED
    assert "conflicts" in facts["payments"].source


def test_confirmed_fact_without_description():
    facts = FeatureDetector().detect(
        "",
        confirmed={"authentication": True}
    )

    assert facts["authentication"].value is True
    assert facts["authentication"].status == FactStatus.CONFIRMED


def test_conflicting_textual_evidence():
    facts = FeatureDetector().detect(
        "Add payments. No payments."
    )

    assert facts["payments"].value is None
    assert facts["payments"].status == FactStatus.UNKNOWN
    assert "Conflicting" in facts["payments"].source


def test_case_insensitive_detection():
    facts = FeatureDetector().detect(
        "Use POSTGRESQL and REACT"
    )

    assert facts["sql_database"].value is True
    assert facts["user_interface"].value is True


def test_partial_word_not_detected():
    facts = FeatureDetector().detect(
        "The catalogin identifier"
    )

    assert facts["authentication"].value is None


def test_unknown_confirmed_feature_rejected():
    with pytest.raises(ValueError):
        FeatureDetector().detect(
            "",
            confirmed={"unknown_feature": True}
        )


def test_invalid_confirmed_value_rejected():
    with pytest.raises(TypeError):
        FeatureDetector().detect(
            "",
            confirmed={"payments": "yes"}
        )


def test_empty_description():
    facts = FeatureDetector().detect("")

    assert all(
        fact.status == FactStatus.UNKNOWN
        for fact in facts.values()
    )


def test_invalid_description_rejected():
    with pytest.raises(TypeError):
        FeatureDetector().detect(None)
import json

import pytest

from zeroblind.oracle import (
    DiscoveryEngine,
    KnowledgeRegistryError
)


def find_rule(report, rule_id):
    return next(
        rule
        for rule in report["rules"]
        if rule["rule_id"] == rule_id
    )


def test_payment_risk_priority():
    report = DiscoveryEngine().discover(
        "Build a website with online payments"
    )

    assert (
        report["next_question"]["id"]
        == "feature:payments"
    )

    assert (
        report["risk_summary"]["highest_potential_risk"]
        == "critical"
    )


def test_contextual_production_risk():
    report = DiscoveryEngine().discover(
        "",
        confirmed={
            "production_deployment": True,
            "public_api": True
        }
    )

    rule = find_rule(report, "API-001")

    assert rule["risk_assessment"]["baseline"] == "moderate"
    assert rule["risk_assessment"]["contextual"] == "high"


def test_assumed_production_does_not_escalate_risk():
    report = DiscoveryEngine().discover(
        "Production deployment",
        confirmed={"public_api": True}
    )

    rule = find_rule(report, "API-001")

    assert rule["risk_assessment"]["contextual"] == "moderate"


def test_question_deduplication():
    report = DiscoveryEngine().discover(
        "Production deployment"
    )

    questions = [
        question
        for question in report["questions"]
        if question["id"] == "feature:production_deployment"
    ]

    assert len(questions) == 1

    assert set(questions[0]["related_rules"]) == {
        "PERF-001",
        "OPS-001"
    }


def test_dependency_ordering():
    report = DiscoveryEngine().discover(
        "Use PostgreSQL"
    )

    questions = {
        question["id"]
        for question in report["questions"]
    }

    assert "feature:sql_database" in questions
    assert "feature:untrusted_input" not in questions


def test_next_dependency_after_confirmation():
    report = DiscoveryEngine().discover(
        "",
        confirmed={"sql_database": True}
    )

    questions = {
        question["id"]
        for question in report["questions"]
    }

    assert "feature:sql_database" not in questions
    assert "feature:untrusted_input" in questions


def test_answered_design_question_not_repeated():
    report = DiscoveryEngine().discover(
        "",
        confirmed={"payments": True},
        decisions={
            "PAY-001": "Use provider webhook verification"
        }
    )

    ids = {
        question["id"]
        for question in report["questions"]
    }

    assert "design:PAY-001" not in ids


def test_contradiction_reporting():
    report = DiscoveryEngine().discover(
        "Add payments. No payments."
    )

    assert any(
        item["feature"] == "payments"
        for item in report["contradictions"]
    )

    assert report["discovery_complete"] is False


def test_irrelevant_payment_questions_not_generated():
    report = DiscoveryEngine().discover(
        "Build a static landing page"
    )

    ids = {
        question["id"]
        for question in report["questions"]
    }

    assert "feature:payments" not in ids
    assert "design:PAY-001" not in ids


def test_decisions_do_not_prove_verification():
    report = DiscoveryEngine().discover(
        "",
        confirmed={"payments": True},
        decisions={
            "PAY-001": "Use idempotency and signed webhooks"
        }
    )

    rule = find_rule(report, "PAY-001")

    assert rule["verification_status"] == "not_verified"


def test_empty_description_requires_scope():
    report = DiscoveryEngine().discover("")

    assert report["next_question"]["id"] == "scope:project"
    assert report["discovery_complete"] is False
    assert report["risk_summary"]["unassessed_rules"] > 0


def test_confirmed_negative_excludes_rule():
    report = DiscoveryEngine().discover(
        "",
        confirmed={"payments": False}
    )

    assert "PAY-001" in report["not_applicable_rule_ids"]


def test_unknown_decision_rule_rejected():
    with pytest.raises(KnowledgeRegistryError):
        DiscoveryEngine().discover(
            "",
            decisions={"UNKNOWN-999": "Some answer"}
        )


def test_empty_decision_rejected():
    with pytest.raises(ValueError):
        DiscoveryEngine().discover(
            "",
            decisions={"PAY-001": " "}
        )


def test_discovery_report_serializable():
    report = DiscoveryEngine().discover(
        "Build a website with PostgreSQL and payments"
    )

    encoded = json.dumps(report)
    decoded = json.loads(encoded)

    assert decoded["schema_version"] == 1
    assert "facts" in decoded
    assert "questions" in decoded
    assert "risk_summary" in decoded
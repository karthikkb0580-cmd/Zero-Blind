import pytest

from zeroblind.oracle import (
    Applicability,
    FactStatus,
    FeatureDetector,
    KnowledgeRegistry,
    ProjectFact,
    RuleEvaluator
)


def confirmed_fact(name, value):
    return ProjectFact(
        name=name,
        value=value,
        status=FactStatus.CONFIRMED
    )


def test_applicable_rule():
    registry = KnowledgeRegistry()
    evaluator = RuleEvaluator(registry)

    facts = {
        "authentication": confirmed_fact(
            "authentication",
            True
        )
    }

    result = evaluator.evaluate(
        registry.get("AUTH-001"),
        facts
    )

    assert result.applicability == Applicability.APPLICABLE


def test_not_applicable_rule():
    registry = KnowledgeRegistry()

    facts = {
        "payments": confirmed_fact(
            "payments",
            False
        )
    }

    result = RuleEvaluator(registry).evaluate(
        registry.get("PAY-001"),
        facts
    )

    assert result.applicability == Applicability.NOT_APPLICABLE


def test_unknown_rule():
    registry = KnowledgeRegistry()

    result = RuleEvaluator(registry).evaluate(
        registry.get("SQL-001"),
        {}
    )

    assert result.applicability == Applicability.UNKNOWN


def test_multiple_conditions_confirmed():
    registry = KnowledgeRegistry()

    facts = {
        "sql_database": confirmed_fact(
            "sql_database",
            True
        ),
        "untrusted_input": confirmed_fact(
            "untrusted_input",
            True
        )
    }

    result = RuleEvaluator(registry).evaluate(
        registry.get("SQL-001"),
        facts
    )

    assert result.applicability == Applicability.APPLICABLE
    assert len(result.matched_features) == 2


def test_missing_condition_remains_unknown():
    registry = KnowledgeRegistry()

    facts = {
        "sql_database": confirmed_fact(
            "sql_database",
            True
        )
    }

    result = RuleEvaluator(registry).evaluate(
        registry.get("SQL-001"),
        facts
    )

    assert result.applicability == Applicability.UNKNOWN
    assert "untrusted_input" in result.unresolved_features
    assert result.candidate is True
    assert result.provisional is False


def test_contradiction_overrides_unknown():
    registry = KnowledgeRegistry()

    facts = {
        "sql_database": confirmed_fact(
            "sql_database",
            False
        )
    }

    result = RuleEvaluator(registry).evaluate(
        registry.get("SQL-001"),
        facts
    )

    assert result.applicability == Applicability.NOT_APPLICABLE
    assert result.candidate is False


def test_assumed_fact_is_not_confirmed():
    registry = KnowledgeRegistry()

    facts = FeatureDetector(registry).detect(
        "Use online payments"
    )

    result = RuleEvaluator(registry).evaluate(
        registry.get("PAY-001"),
        facts
    )

    assert result.applicability == Applicability.UNKNOWN
    assert result.provisional is True


def test_negative_assumption_is_not_confirmed_false():
    registry = KnowledgeRegistry()

    facts = FeatureDetector(registry).detect(
        "No payments"
    )

    result = RuleEvaluator(registry).evaluate(
        registry.get("PAY-001"),
        facts
    )

    assert result.applicability == Applicability.UNKNOWN
    assert result.provisional is False
    assert result.candidate is False


def test_evaluate_all_rules():
    registry = KnowledgeRegistry()

    facts = FeatureDetector(registry).detect(
        "Build a website using PostgreSQL"
    )

    results = RuleEvaluator(registry).evaluate_all(
        facts
    )

    assert len(results) == len(registry)


def test_applicable_rules_filter():
    facts = FeatureDetector().detect(
        "",
        confirmed={"payments": True}
    )

    results = RuleEvaluator().applicable_rules(
        facts
    )

    assert results
    assert all(
        result.applicability == Applicability.APPLICABLE
        for result in results
    )


def test_candidate_rules_filter():
    facts = FeatureDetector().detect(
        "Use PostgreSQL and online payments"
    )

    results = RuleEvaluator().candidate_rules(facts)

    assert any(
        result.rule.id == "PAY-001"
        for result in results
    )

    assert all(
        result.candidate
        for result in results
    )


def test_unknown_rules_filter():
    results = RuleEvaluator().unknown_rules({})

    assert results

    assert all(
        result.applicability == Applicability.UNKNOWN
        for result in results
    )


def test_serialization():
    registry = KnowledgeRegistry()

    result = RuleEvaluator(registry).evaluate(
        registry.get("PAY-001"),
        {}
    )

    data = result.to_dict()

    assert data["rule_id"] == "PAY-001"
    assert data["applicability"] == "unknown"
    assert "controls" in data
    assert "verification" in data
    assert "residual_risk" in data


def test_mismatched_fact_name_rejected():
    facts = {
        "payments": confirmed_fact(
            "authentication",
            True
        )
    }

    with pytest.raises(ValueError):
        RuleEvaluator().evaluate_all(facts)


def test_invalid_unknown_fact_rejected():
    facts = {
        "payments": ProjectFact(
            name="payments",
            value=True,
            status=FactStatus.UNKNOWN
        )
    }

    with pytest.raises(ValueError):
        RuleEvaluator().evaluate_all(facts)


def test_invalid_confirmed_fact_rejected():
    facts = {
        "payments": ProjectFact(
            name="payments",
            value=None,
            status=FactStatus.CONFIRMED
        )
    }

    with pytest.raises(ValueError):
        RuleEvaluator().evaluate_all(facts)


def test_invalid_feature_rejected():
    facts = {
        "invalid_feature": confirmed_fact(
            "invalid_feature",
            True
        )
    }

    with pytest.raises(ValueError):
        RuleEvaluator().evaluate_all(facts)


def test_discovery_integration():
    registry = KnowledgeRegistry()

    facts = FeatureDetector(registry).detect(
        "Build a website using PostgreSQL "
        "with login and online payments",
        confirmed={
            "authentication": True,
            "payments": True,
            "sql_database": True,
            "untrusted_input": True
        }
    )

    results = RuleEvaluator(registry).applicable_rules(
        facts
    )

    rule_ids = {
        result.rule.id
        for result in results
    }

    assert "AUTH-001" in rule_ids
    assert "PAY-001" in rule_ids
    assert "SQL-001" in rule_ids
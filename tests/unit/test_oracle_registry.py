import json

import pytest

from importlib.resources import files

from zeroblind.oracle import (
    EngineeringRule,
    KnowledgeRegistry,
    KnowledgeRegistryError
)


def load_data():
    return json.loads(
        files("zeroblind.oracle")
        .joinpath("knowledge.json")
        .read_text(encoding="utf-8")
    )


def write_data(tmp_path, data):
    path = tmp_path / "knowledge.json"

    path.write_text(
        json.dumps(data),
        encoding="utf-8"
    )

    return path


def test_registry_loads_rules():
    registry = KnowledgeRegistry()

    assert len(registry) >= 12


def test_get_rule():
    registry = KnowledgeRegistry()

    rule = registry.get("SQL-001")

    assert isinstance(rule, EngineeringRule)
    assert rule.domain == "database"
    assert rule.risk == "high"


def test_unknown_rule_rejected():
    registry = KnowledgeRegistry()

    with pytest.raises(KnowledgeRegistryError):
        registry.get("UNKNOWN-999")


def test_find_by_domain():
    registry = KnowledgeRegistry()

    rules = registry.find_by_domain("database")

    assert rules
    assert all(
        rule.domain == "database"
        for rule in rules
    )


def test_find_by_specialist():
    registry = KnowledgeRegistry()

    rules = registry.find_by_specialist("vault")

    assert rules
    assert all(
        rule.specialist == "vault"
        for rule in rules
    )


def test_find_by_feature():
    registry = KnowledgeRegistry()

    rules = registry.find_by_feature("payments")

    assert any(
        rule.id == "PAY-001"
        for rule in rules
    )


def test_duplicate_rules_rejected(tmp_path):
    data = load_data()
    data["rules"].append(data["rules"][0])

    path = write_data(tmp_path, data)

    with pytest.raises(
        KnowledgeRegistryError,
        match="Duplicate"
    ):
        KnowledgeRegistry(path)


def test_invalid_risk_rejected(tmp_path):
    data = load_data()
    data["rules"][0]["risk"] = "extreme"

    path = write_data(tmp_path, data)

    with pytest.raises(KnowledgeRegistryError):
        KnowledgeRegistry(path)


def test_missing_required_field_rejected(tmp_path):
    data = load_data()

    del data["rules"][0]["question"]

    path = write_data(tmp_path, data)

    with pytest.raises(KnowledgeRegistryError):
        KnowledgeRegistry(path)


def test_invalid_conditions_rejected(tmp_path):
    data = load_data()
    data["rules"][0]["when"] = {}

    path = write_data(tmp_path, data)

    with pytest.raises(KnowledgeRegistryError):
        KnowledgeRegistry(path)


def test_invalid_schema_version_rejected(tmp_path):
    data = load_data()
    data["schema_version"] = 999

    path = write_data(tmp_path, data)

    with pytest.raises(KnowledgeRegistryError):
        KnowledgeRegistry(path)


def test_malformed_json_rejected(tmp_path):
    path = tmp_path / "knowledge.json"

    path.write_text(
        "{invalid json",
        encoding="utf-8"
    )

    with pytest.raises(KnowledgeRegistryError):
        KnowledgeRegistry(path)


def test_domains_are_unique():
    registry = KnowledgeRegistry()

    domains = registry.domains()

    assert len(domains) == len(set(domains))
    assert "database" in domains


def test_features_are_unique():
    registry = KnowledgeRegistry()

    features = registry.features()

    assert len(features) == len(set(features))
    assert "authentication" in features
    assert "payments" in features


def test_unknown_domain_returns_empty():
    registry = KnowledgeRegistry()

    assert registry.find_by_domain("unknown") == ()
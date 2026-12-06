from zeroblind.core.registry import SkillRegistry
from zeroblind.models.enums import Mode, Specialist


def test_registry_loads_all_modules():
    registry = SkillRegistry()

    assert len(registry.list_all()) == 9


def test_find_database_specialist():
    registry = SkillRegistry()

    modules = registry.find_by_domain("database")

    assert len(modules) == 1
    assert modules[0].id == Specialist.VAULT


def test_find_deployment_modules():
    registry = SkillRegistry()

    modules = registry.find_by_mode(Mode.DEPLOY)
    identifiers = {module.id for module in modules}

    assert Specialist.NEXUS in identifiers
    assert Specialist.GUARDIAN in identifiers


def test_unknown_domain():
    registry = SkillRegistry()

    assert registry.find_by_domain("unknown") == ()
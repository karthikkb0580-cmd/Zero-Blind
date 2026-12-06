import pytest

from zeroblind.context.manager import ContextManager


def test_initialize_context(tmp_path):
    manager = ContextManager(tmp_path)

    context = manager.initialize("Demo Application")

    assert manager.exists()
    assert context["project_name"] == "Demo Application"
    assert context["risk_level"] == "unknown"
    assert context["architecture_approved"] is False


def test_load_context(tmp_path):
    manager = ContextManager(tmp_path)

    original = manager.initialize("Test Project")
    loaded = manager.load()

    assert loaded == original


def test_context_does_not_overwrite(tmp_path):
    manager = ContextManager(tmp_path)

    manager.initialize("Original Project")

    with pytest.raises(FileExistsError):
        manager.initialize("New Project")

    assert manager.load()["project_name"] == "Original Project"


def test_empty_project_name_rejected(tmp_path):
    manager = ContextManager(tmp_path)

    with pytest.raises(ValueError):
        manager.initialize(" ")


def test_requirements_and_assumptions_are_separate(tmp_path):
    manager = ContextManager(tmp_path)

    context = manager.initialize("Test Project")

    assert context["confirmed_requirements"] == []
    assert context["assumptions"] == []
    assert context["open_questions"] == []
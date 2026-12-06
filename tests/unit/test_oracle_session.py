import json

import pytest

from zeroblind.oracle.session import (
    DiscoverySession,
    SessionError,
    SessionStore
)


def test_missing_session(tmp_path):
    store = SessionStore(tmp_path)

    assert store.load() is None


def test_session_roundtrip(tmp_path):
    store = SessionStore(tmp_path)

    original = DiscoverySession(
        description="Build a website",
        confirmed={"authentication": True},
        decisions={"AUTH-001": "Use established authentication"}
    )

    path = store.save(original)

    assert path.exists()
    assert store.load() == original


def test_session_path(tmp_path):
    store = SessionStore(tmp_path)

    path = store.save(DiscoverySession())

    assert path == tmp_path / ".zeroblind" / "oracle.json"


def test_invalid_workspace(tmp_path):
    with pytest.raises(SessionError):
        SessionStore(tmp_path / "missing")


def test_invalid_schema_rejected():
    data = DiscoverySession().to_dict()
    data["schema_version"] = 999

    with pytest.raises(SessionError):
        DiscoverySession.from_dict(data)


def test_invalid_confirmation_rejected():
    data = DiscoverySession().to_dict()
    data["confirmed"] = {"payments": "yes"}

    with pytest.raises(SessionError):
        DiscoverySession.from_dict(data)


def test_invalid_json_rejected(tmp_path):
    store = SessionStore(tmp_path)
    store.directory.mkdir()

    store.path.write_text(
        "{invalid",
        encoding="utf-8"
    )

    with pytest.raises(SessionError):
        store.load()


def test_session_update(tmp_path):
    store = SessionStore(tmp_path)

    store.save(
        DiscoverySession(
            description="Build an application"
        )
    )

    session = store.load()
    session.confirmed["payments"] = True

    store.save(session)

    data = json.loads(
        store.path.read_text(encoding="utf-8")
    )

    assert data["confirmed"]["payments"] is True
    assert list(store.directory.glob("*.tmp")) == []
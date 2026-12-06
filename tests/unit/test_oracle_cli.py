import json
import sys

import pytest

import zeroblind.entrypoint as entrypoint

from zeroblind.oracle.cli import (
    main,
    parse_confirmations,
    parse_decisions
)

from zeroblind.oracle.session import SessionStore


def test_parse_confirmations():
    result = parse_confirmations([
        "payments=true",
        "backups=false"
    ])

    assert result == {
        "payments": True,
        "backups": False
    }


def test_conflicting_confirmations():
    with pytest.raises(ValueError):
        parse_confirmations([
            "payments=true",
            "payments=false"
        ])


def test_invalid_confirmation():
    with pytest.raises(ValueError):
        parse_confirmations(["payments=yes"])


def test_parse_decisions():
    result = parse_decisions([
        "PAY-001=Use signed webhooks"
    ])

    assert result["PAY-001"] == "Use signed webhooks"


def test_discover_command(capsys):
    status = main([
        "discover",
        "Build a website with payments"
    ])

    report = json.loads(capsys.readouterr().out)

    assert status == 0
    assert report["next_question"]["id"] == "feature:payments"


def test_discover_confirmed_feature(capsys):
    status = main([
        "discover",
        "Build an application",
        "--confirm",
        "payments=true"
    ])

    report = json.loads(capsys.readouterr().out)

    assert status == 0
    assert "PAY-001" in report["applicable_rule_ids"]


def test_discover_persists_session(tmp_path, capsys):
    status = main([
        "discover",
        "Build a website",
        "--workspace",
        str(tmp_path),
        "--confirm",
        "authentication=true"
    ])

    capsys.readouterr()

    session = SessionStore(tmp_path).load()

    assert status == 0
    assert session.confirmed["authentication"] is True


@pytest.mark.parametrize(
    "command,expected_key",
    [
        ("risks", "risk_summary"),
        ("questions", "questions"),
        ("report", "facts")
    ]
)
def test_saved_session_commands(
    tmp_path,
    capsys,
    command,
    expected_key
):
    main([
        "discover",
        "Build a website",
        "--workspace",
        str(tmp_path)
    ])

    capsys.readouterr()

    status = main([
        command,
        "--workspace",
        str(tmp_path)
    ])

    data = json.loads(capsys.readouterr().out)

    assert status == 0
    assert expected_key in data


def test_missing_session_rejected(tmp_path, capsys):
    status = main([
        "report",
        "--workspace",
        str(tmp_path)
    ])

    assert status == 1
    assert "No discovery session" in capsys.readouterr().err


def test_description_overwrite_rejected(tmp_path, capsys):
    main([
        "discover",
        "First project",
        "--workspace",
        str(tmp_path)
    ])

    capsys.readouterr()

    status = main([
        "discover",
        "Second project",
        "--workspace",
        str(tmp_path)
    ])

    assert status == 1

    session = SessionStore(tmp_path).load()

    assert session.description == "First project"


def test_explicit_restart(tmp_path, capsys):
    main([
        "discover",
        "First project",
        "--workspace",
        str(tmp_path)
    ])

    capsys.readouterr()

    status = main([
        "discover",
        "Second project",
        "--workspace",
        str(tmp_path),
        "--restart"
    ])

    assert status == 0

    session = SessionStore(tmp_path).load()

    assert session.description == "Second project"


def test_changed_confirmation_clears_decisions(
    tmp_path,
    capsys
):
    main([
        "discover",
        "Build an application",
        "--workspace",
        str(tmp_path),
        "--confirm",
        "payments=true",
        "--decision",
        "PAY-001=Use verified payments"
    ])

    capsys.readouterr()

    status = main([
        "discover",
        "--workspace",
        str(tmp_path),
        "--confirm",
        "payments=false"
    ])

    assert status == 0

    session = SessionStore(tmp_path).load()

    assert session.decisions == {}
    assert session.confirmed["payments"] is False


def test_interactive_discovery(monkeypatch, capsys):
    answers = iter(["yes", "Use signed webhooks", "exit"])

    monkeypatch.setattr(
        "builtins.input",
        lambda: next(answers)
    )

    status = main([
        "discover",
        "Build a website with payments",
        "--interactive"
    ])

    report = json.loads(capsys.readouterr().out)

    assert status == 0
    assert report["facts"]["payments"]["value"] is True
    assert report["decisions"]["PAY-001"] == "Use signed webhooks"


def test_entrypoint_preserves_core(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["zeroblind", "modules"]
    )

    monkeypatch.setattr(
        entrypoint,
        "core_main",
        lambda: 0
    )

    assert entrypoint.main() == 0


def test_entrypoint_routes_oracle(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["zeroblind", "discover", "Build a website"]
    )

    received = []

    def fake_oracle(args):
        received.extend(args)
        return 0

    monkeypatch.setattr(
        entrypoint,
        "oracle_main",
        fake_oracle
    )

    assert entrypoint.main() == 0
    assert received == ["discover", "Build a website"]
import json

from zeroblind.cli import main


def test_list_modules(capsys):
    result = main(["modules"])

    output = json.loads(capsys.readouterr().out)

    assert result == 0
    assert len(output) == 9


def test_route_command(capsys):
    result = main([
        "route",
        "design",
        "--domain",
        "frontend"
    ])

    output = json.loads(capsys.readouterr().out)

    assert result == 0
    assert any(
        item["specialist"] == "vision"
        for item in output
    )


def test_initialize_command(tmp_path, capsys):
    result = main([
        "init",
        "--name",
        "Demo",
        "--workspace",
        str(tmp_path)
    ])

    output = json.loads(capsys.readouterr().out)

    assert result == 0
    assert output["project_name"] == "Demo"


def test_invalid_domain(capsys):
    result = main([
        "route",
        "build",
        "--domain",
        "unknown"
    ])

    output = capsys.readouterr()

    assert result == 1
    assert "Unknown domain" in output.err
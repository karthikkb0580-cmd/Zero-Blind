import json
import os
import tempfile

from dataclasses import dataclass, field
from pathlib import Path


class SessionError(ValueError):
    pass


@dataclass(slots=True)
class DiscoverySession:
    description: str = ""
    confirmed: dict[str, bool] = field(default_factory=dict)
    decisions: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "schema_version": 1,
            "description": self.description,
            "confirmed": dict(self.confirmed),
            "decisions": dict(self.decisions)
        }

    @classmethod
    def from_dict(cls, data: dict) -> "DiscoverySession":
        if not isinstance(data, dict):
            raise SessionError("Invalid session document")

        if (
            type(data.get("schema_version")) is not int
            or data["schema_version"] != 1
        ):
            raise SessionError("Unsupported session schema")

        description = data.get("description")
        confirmed = data.get("confirmed")
        decisions = data.get("decisions")

        if not isinstance(description, str):
            raise SessionError("Invalid project description")

        if not isinstance(confirmed, dict):
            raise SessionError("Invalid confirmed facts")

        if not isinstance(decisions, dict):
            raise SessionError("Invalid engineering decisions")

        for key, value in confirmed.items():
            if not isinstance(key, str) or type(value) is not bool:
                raise SessionError("Invalid confirmed fact")

        for key, value in decisions.items():
            if (
                not isinstance(key, str)
                or not isinstance(value, str)
                or not value.strip()
            ):
                raise SessionError("Invalid engineering decision")

        return cls(
            description=description,
            confirmed=dict(confirmed),
            decisions=dict(decisions)
        )


class SessionStore:
    def __init__(self, workspace: str | Path) -> None:
        self.workspace = Path(workspace).resolve()

        if not self.workspace.is_dir():
            raise SessionError("Workspace must be an existing directory")

        self.directory = self.workspace / ".zeroblind"
        self.path = self.directory / "oracle.json"

        self._check_paths()

    def _check_paths(self) -> None:
        if self.directory.is_symlink():
            raise SessionError("Symbolic session directory rejected")

        if self.path.is_symlink():
            raise SessionError("Symbolic session file rejected")

        if not self.path.resolve().is_relative_to(self.workspace):
            raise SessionError("Session path escapes workspace")

    def load(self) -> DiscoverySession | None:
        self._check_paths()

        if not self.path.exists():
            return None

        try:
            data = json.loads(
                self.path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeError, ValueError) as exc:
            raise SessionError(
                f"Unable to read discovery session: {exc}"
            ) from exc

        return DiscoverySession.from_dict(data)

    def save(self, session: DiscoverySession) -> Path:
        self._check_paths()

        data = session.to_dict()
        DiscoverySession.from_dict(data)

        self.directory.mkdir(parents=True, exist_ok=True)

        self._check_paths()

        temporary_path = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.directory,
                prefix=".oracle-",
                suffix=".tmp",
                delete=False
            ) as temporary:
                temporary_path = Path(temporary.name)

                json.dump(
                    data,
                    temporary,
                    indent=2,
                    ensure_ascii=False,
                    allow_nan=False
                )

                temporary.flush()
                os.fsync(temporary.fileno())

            os.replace(temporary_path, self.path)

        finally:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)

        return self.path
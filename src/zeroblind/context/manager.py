import json
from datetime import UTC, datetime
from pathlib import Path

from zeroblind.core.config import settings
from zeroblind.models.enums import RiskLevel


class ContextManager:
    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace.resolve()
        self.path = settings.context_path(self.workspace)

    def initialize(self, name: str) -> dict:
        normalized = name.strip()

        if not normalized:
            raise ValueError("Project name cannot be empty")

        if len(normalized) > 120:
            raise ValueError("Project name is too long")

        if not self.workspace.is_dir():
            raise ValueError("Workspace must be an existing directory")

        if not self.path.resolve().is_relative_to(self.workspace):
            raise ValueError("Context path escapes workspace")

        timestamp = datetime.now(UTC).isoformat()

        context = {
            "schema_version": settings.schema_version,
            "project_name": normalized,
            "created_at": timestamp,
            "updated_at": timestamp,
            "risk_level": RiskLevel.UNKNOWN.value,
            "architecture_approved": False,
            "confirmed_requirements": [],
            "non_functional_requirements": [],
            "constraints": [],
            "assumptions": [],
            "open_questions": [],
            "decisions": [],
            "security_controls": [],
            "verification_evidence": []
        }

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with self.path.open(
            "x",
            encoding="utf-8"
        ) as file:
            json.dump(
                context,
                file,
                indent=2,
                ensure_ascii=False
            )

        return context

    def exists(self) -> bool:
        return self.path.is_file()

    def load(self) -> dict:
        if not self.path.resolve().is_relative_to(self.workspace):
            raise ValueError("Context path escapes workspace")

        with self.path.open(
            "r",
            encoding="utf-8-sig"
        ) as file:
            context = json.load(file)

        if not isinstance(context, dict):
            raise ValueError("Invalid project context")

        if context.get("schema_version") != settings.schema_version:
            raise ValueError("Unsupported context schema")

        return context
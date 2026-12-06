from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    version: str = "0.1.0"
    application_name: str = "ZeroBlind"
    context_directory: str = ".zeroblind"
    context_filename: str = "project.json"
    schema_version: int = 1

    def context_path(self, workspace: Path) -> Path:
        return (
            workspace.resolve()
            / self.context_directory
            / self.context_filename
        )


settings = Settings()
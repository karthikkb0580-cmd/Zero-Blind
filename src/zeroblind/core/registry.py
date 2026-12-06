import json
from dataclasses import dataclass
from importlib.resources import files

from zeroblind.models.enums import Mode, Specialist


@dataclass(frozen=True, slots=True)
class Module:
    id: Specialist
    name: str
    description: str
    status: str
    modes: tuple[Mode, ...]
    domains: tuple[str, ...]


class SkillRegistry:
    def __init__(self) -> None:
        self.modules = self._load()

    def _load(self) -> dict[Specialist, Module]:
        resource = files("zeroblind.core").joinpath("modules.json")

        data = json.loads(
            resource.read_text(encoding="utf-8-sig")
        )

        if data.get("schema_version") != 1:
            raise ValueError("Unsupported registry schema")

        modules = {}

        for item in data["modules"]:
            module = Module(
                id=Specialist(item["id"]),
                name=item["name"],
                description=item["description"],
                status=item["status"],
                modes=tuple(Mode(mode) for mode in item["modes"]),
                domains=tuple(
                    domain.strip().lower()
                    for domain in item["domains"]
                )
            )

            if module.id in modules:
                raise ValueError(
                    f"Duplicate module: {module.id}"
                )

            if module.status not in {"planned", "available"}:
                raise ValueError(
                    f"Invalid module status: {module.status}"
                )

            modules[module.id] = module

        if set(modules) != set(Specialist):
            raise ValueError("Incomplete specialist registry")

        return modules

    def get(self, specialist: Specialist) -> Module:
        return self.modules[specialist]

    def list_all(self) -> tuple[Module, ...]:
        return tuple(self.modules.values())

    def find_by_mode(self, mode: Mode) -> tuple[Module, ...]:
        return tuple(
            module
            for module in self.modules.values()
            if mode in module.modes
        )

    def find_by_domain(self, domain: str) -> tuple[Module, ...]:
        normalized = domain.strip().lower()

        return tuple(
            module
            for module in self.modules.values()
            if normalized in module.domains
        )
import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from zeroblind.context.manager import ContextManager
from zeroblind.core.config import settings
from zeroblind.core.registry import SkillRegistry
from zeroblind.core.router import SkillRouter
from zeroblind.models.enums import Mode, RiskLevel


def print_json(data: object) -> None:
    print(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False
        )
    )


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zeroblind",
        description="ZeroBlind Engineering Intelligence"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=settings.version
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True
    )

    commands.add_parser("modules")

    route = commands.add_parser("route")

    route.add_argument(
        "mode",
        choices=[mode.value for mode in Mode]
    )

    route.add_argument(
        "--domain",
        action="append",
        default=[]
    )

    route.add_argument(
        "--risk",
        choices=[risk.value for risk in RiskLevel],
        default=RiskLevel.UNKNOWN.value
    )

    route.add_argument(
        "--no-teaching",
        action="store_true"
    )

    initialize = commands.add_parser("init")

    initialize.add_argument(
        "--name",
        required=True
    )

    initialize.add_argument(
        "--workspace",
        type=Path,
        default=Path.cwd()
    )

    context = commands.add_parser("context")

    context.add_argument(
        "--workspace",
        type=Path,
        default=Path.cwd()
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = create_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "modules":
            registry = SkillRegistry()

            print_json([
                asdict(module)
                for module in registry.list_all()
            ])

        elif args.command == "route":
            router = SkillRouter()

            decisions = router.route(
                mode=Mode(args.mode),
                domains=tuple(args.domain),
                risk=RiskLevel(args.risk),
                teaching=not args.no_teaching
            )

            print_json([
                asdict(decision)
                for decision in decisions
            ])

        elif args.command == "init":
            manager = ContextManager(args.workspace)

            print_json(
                manager.initialize(args.name)
            )

        elif args.command == "context":
            manager = ContextManager(args.workspace)

            print_json(
                manager.load()
            )

        return 0

    except (OSError, ValueError, KeyError, TypeError) as error:
        print(
            f"ZeroBlind error: {error}",
            file=sys.stderr
        )

        return 1
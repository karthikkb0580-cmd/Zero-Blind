import argparse
import json
import sys

from collections.abc import Sequence

from zeroblind.oracle.engine import DiscoveryEngine
from zeroblind.oracle.session import (
    DiscoverySession,
    SessionError,
    SessionStore
)


COMMANDS = frozenset({
    "discover",
    "risks",
    "questions",
    "report"
})


def parse_confirmations(
    values: Sequence[str]
) -> dict[str, bool]:
    result = {}

    for item in values:
        name, separator, value = item.partition("=")

        name = name.strip()
        value = value.strip().casefold()

        if (
            not separator
            or not name
            or value not in {"true", "false"}
        ):
            raise ValueError(
                "Confirmation must use feature=true or feature=false"
            )

        parsed = value == "true"

        if name in result and result[name] != parsed:
            raise ValueError(
                f"Conflicting confirmations: {name}"
            )

        result[name] = parsed

    return result


def parse_decisions(
    values: Sequence[str]
) -> dict[str, str]:
    result = {}

    for item in values:
        rule_id, separator, answer = item.partition("=")

        rule_id = rule_id.strip()
        answer = answer.strip()

        if not separator or not rule_id or not answer:
            raise ValueError(
                "Decision must use RULE-ID=answer"
            )

        if rule_id in result and result[rule_id] != answer:
            raise ValueError(
                f"Conflicting decisions: {rule_id}"
            )

        result[rule_id] = answer

    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zeroblind",
        description="ZeroBlind Oracle engineering discovery"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    discover = subparsers.add_parser("discover")

    discover.add_argument(
        "description",
        nargs="?",
        default=None
    )

    discover.add_argument("--workspace")
    discover.add_argument("--interactive", action="store_true")
    discover.add_argument("--restart", action="store_true")
    discover.add_argument("--confirm", action="append", default=[])
    discover.add_argument("--decision", action="append", default=[])

    for command in ("risks", "questions", "report"):
        child = subparsers.add_parser(command)
        child.add_argument("--workspace", required=True)

    return parser


def evaluate(
    engine: DiscoveryEngine,
    session: DiscoverySession
) -> dict:
    return engine.discover(
        session.description,
        confirmed=session.confirmed,
        decisions=session.decisions
    )


def emit(data) -> None:
    print(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=True
        )
    )


def prompt(text: str) -> str:
    print(text, file=sys.stderr, flush=True)
    return input().strip()


def interactive_discovery(
    engine: DiscoveryEngine,
    session: DiscoverySession
) -> dict:
    report = evaluate(engine, session)

    while report["next_question"] is not None:
        question = report["next_question"]

        print(
            f"\n[{question['risk'].upper()}] {question['text']}",
            file=sys.stderr
        )

        print(
            f"Why: {question['why']}",
            file=sys.stderr
        )

        try:
            if question["kind"] == "confirmation":
                answer = prompt(
                    "Answer yes/no, or skip/exit:"
                ).casefold()

                if answer in {"skip", "exit", ""}:
                    break

                if answer not in {"yes", "no", "y", "n"}:
                    print(
                        "Please enter yes or no.",
                        file=sys.stderr
                    )
                    continue

                session.confirmed[question["feature"]] = (
                    answer in {"yes", "y"}
                )

            elif question["kind"] == "design":
                answer = prompt(
                    "Enter your engineering decision, or skip/exit:"
                )

                if answer.casefold() in {"skip", "exit", ""}:
                    break

                for rule_id in question["related_rules"]:
                    session.decisions[rule_id] = answer

            else:
                answer = prompt(
                    "Describe the project, or skip/exit:"
                )

                if answer.casefold() in {"skip", "exit", ""}:
                    break

                session.description = (
                    f"{session.description}\n{answer}".strip()
                )

        except EOFError:
            break

        report = evaluate(engine, session)

    return report


def discover_command(
    args: argparse.Namespace,
    engine: DiscoveryEngine
) -> dict:
    store = (
        SessionStore(args.workspace)
        if args.workspace is not None
        else None
    )

    if args.restart and store is None:
        raise SessionError(
            "--restart requires an explicit workspace"
        )

    existing = (
        store.load()
        if store is not None and not args.restart
        else None
    )

    session = (
        existing
        if existing is not None
        else DiscoverySession()
    )

    if args.description is not None:
        description = args.description.strip()

        if (
            existing is not None
            and existing.description != description
        ):
            raise SessionError(
                "Existing project description differs. "
                "Use --restart to begin a new discovery session."
            )

        session.description = description

    confirmations = parse_confirmations(args.confirm)
    decisions = parse_decisions(args.decision)

    corrected = any(
        name in session.confirmed
        and session.confirmed[name] != value
        for name, value in confirmations.items()
    )

    if corrected:
        session.decisions.clear()

        print(
            "Confirmed facts changed; previous decisions "
            "were cleared for reassessment.",
            file=sys.stderr
        )

    session.confirmed.update(confirmations)
    session.decisions.update(decisions)

    if (
        not session.description
        and not session.confirmed
        and not args.interactive
    ):
        raise SessionError(
            "Provide a project description, confirmed facts "
            "or use --interactive"
        )

    report = evaluate(engine, session)

    if args.interactive:
        report = interactive_discovery(
            engine,
            session
        )

    if store is not None:
        store.save(session)

    return report


def load_report(
    workspace: str,
    engine: DiscoveryEngine
) -> dict:
    store = SessionStore(workspace)
    session = store.load()

    if session is None:
        raise SessionError(
            "No discovery session found in this workspace"
        )

    return evaluate(engine, session)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        engine = DiscoveryEngine()

        if args.command == "discover":
            report = discover_command(args, engine)
            emit(report)

        else:
            report = load_report(
                args.workspace,
                engine
            )

            if args.command == "risks":
                emit({
                    "risk_summary": report["risk_summary"],
                    "applicable_rule_ids": report["applicable_rule_ids"],
                    "potential_rule_ids": report["potential_rule_ids"],
                    "unassessed_rule_ids": report["unassessed_rule_ids"],
                    "contradictions": report["contradictions"]
                })

            elif args.command == "questions":
                emit({
                    "next_question": report["next_question"],
                    "questions": report["questions"]
                })

            else:
                emit(report)

        return 0

    except (ValueError, TypeError, OSError) as exc:
        print(f"ZeroBlind: {exc}", file=sys.stderr)
        return 1

    except KeyboardInterrupt:
        print(
            "\nDiscovery interrupted. Changes from this invocation "
            "were not saved.",
            file=sys.stderr
        )

        return 130
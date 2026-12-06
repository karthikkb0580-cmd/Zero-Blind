import sys

from zeroblind.cli import main as core_main
from zeroblind.oracle.cli import (
    COMMANDS,
    main as oracle_main
)


def main():
    args = sys.argv[1:]

    if args and args[0] in COMMANDS:
        return oracle_main(args)

    if args in (["--help"], ["-h"]):
        try:
            return core_main()
        finally:
            print(
                "\nOracle commands:\n"
                "  discover    Discover engineering requirements\n"
                "  risks       Display project risks\n"
                "  questions   Display unresolved questions\n"
                "  report      Display the discovery report\n"
                "\nRun zeroblind discover --help for details."
            )

    return core_main()
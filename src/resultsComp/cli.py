import argparse
import sys
import os

from resultsComp.io.json_writer import write_empty_results_file


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="resultsComp",
        description="Create vertical comparison plots for experimental results"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    # --------------------------------------------------
    # new_results command
    # --------------------------------------------------
    new_parser = subparsers.add_parser(
        "new_results",
        help="Create a template results JSON file"
    )

    new_parser.add_argument(
        "--json_file",
        required=True,
        help="Output JSON filename (e.g. my_results.json)"
    )

    args = parser.parse_args()

    # --------------------------------------------------
    # Command dispatch
    # --------------------------------------------------
    
    
    if args.command == "new_results":
        if os.path.exists(args.json_file):
            print(f"Error: {args.json_file} already exists. Refusing to overwrite.")
            sys.exit(1)

        write_empty_results_file(args.json_file)
        print(f"Template results file written to: {args.json_file}")
    else:
        # This should never happen, but keeps mypy happy
        parser.print_help()
        sys.exit(1)

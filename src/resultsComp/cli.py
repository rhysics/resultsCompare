import argparse
import sys
import os

from resultsComp.io.json_writer import write_empty_results_file
from resultsComp.io.json_loader import load_results_json
from resultsComp.plotting.vertical import plot_vertical_comparison
from resultsComp.io.json_filter import filter_results_json


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="resultsComp",
        description="Create vertical comparison plots for experimental results"
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # --------------------------------------------------
    # new_results
    # --------------------------------------------------
    new_parser = subparsers.add_parser(
        "new_results", help="Create a template results JSON file")
    new_parser.add_argument("--json_file",
                            required=True,
                            help="Output JSON filename")

    # --------------------------------------------------
    # filter
    # --------------------------------------------------
    filter_parser = subparsers.add_parser(
        "filter", help="Filter results JSON by group and/or subgroup")

    filter_parser.add_argument("json_file", help="Input results JSON file")

    filter_parser.add_argument("--group", help="Group name to keep")

    filter_parser.add_argument("--subgroup", help="Subgroup name to keep")

    filter_parser.add_argument("--output",
                               "-o",
                               required=True,
                               help="Output JSON filename")

    # --------------------------------------------------
    # plot
    # --------------------------------------------------
    plot_parser = subparsers.add_parser(
        "plot", help="Create a vertical comparison plot from a results JSON")

    plot_parser.add_argument("json_file", help="Input results JSON file")

    plot_parser.add_argument(
        "--output",
        "-o",
        default="comparison.pdf",
        help="Output plot filename (default: comparison.pdf)")

    plot_parser.add_argument(
        "--collaboration",
        "--collab",
        choices=["plothist", "CMS", "ATLAS", "LHCb", "ALICE", "DUNE"],
        help="Apply mplhep collaboration style")

    plot_parser.add_argument(
        "--layout",
        choices=["right", "below", "outside", "outside_below"],
        help="Override layout mode from JSON")

    plot_parser.add_argument("--xmin",
                             type=float,
                             help="Override x-axis minimum")

    plot_parser.add_argument("--xmax",
                             type=float,
                             help="Override x-axis maximum")

    args = parser.parse_args()

    # --------------------------------------------------
    # Dispatch
    # --------------------------------------------------
    if args.command == "new_results":
        if os.path.exists(args.json_file):
            print(f"Error: {args.json_file} already exists.")
            sys.exit(1)

        write_empty_results_file(args.json_file)
        print(f"Template results file written to: {args.json_file}")

    elif args.command == "filter":
        filter_results_json(
            input_file=args.json_file,
            output_file=args.output,
            group=args.group,
            subgroup=args.subgroup,
        )

    elif args.command == "plot":
        data = load_results_json(args.json_file)

        plot_vertical_comparison(
            data=data,
            output=args.output,
            collaboration=args.collaboration,
            layout=args.layout,
            x_min=args.xmin,
            x_max=args.xmax,
        )

    else:
        parser.print_help()
        sys.exit(1)

import argparse
import os
import sys
from typing import Union

from resultsCompare.io.json_filter import filter_results_json
from resultsCompare.io.json_loader import load_results_json
from resultsCompare.io.json_writer import write_empty_results_file
from resultsCompare.plotting.vertical import (
    COLLABORATIONS,
    COLUMNS,
    LAYOUTS,
    plot_vertical_comparison,
)


def _positive(text: str) -> float:
    number = float(text)
    if not number > 0:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def _width(text: str) -> Union[float, str]:
    return text if text in COLUMNS else _positive(text)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="resultsCompare",
        description="Create vertical comparison plots for experimental results",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # --------------------------------------------------
    # new_results
    # --------------------------------------------------
    new_parser = subparsers.add_parser(
        "new_results", help="Create a template results file"
    )
    new_parser.add_argument(
        "--json_file", required=True, help="Output file: .json, .yaml or .yml"
    )

    # --------------------------------------------------
    # filter
    # --------------------------------------------------
    filter_parser = subparsers.add_parser(
        "filter", help="Filter results by group and/or subgroup"
    )

    filter_parser.add_argument("json_file", help="Input results file, JSON or YAML")

    filter_parser.add_argument("--group", help="Group name to keep")

    filter_parser.add_argument("--subgroup", help="Subgroup name to keep")

    filter_parser.add_argument(
        "--output", "-o", required=True, help="Output file: .json, .yaml or .yml"
    )

    # --------------------------------------------------
    # plot
    # --------------------------------------------------
    plot_parser = subparsers.add_parser(
        "plot", help="Create a vertical comparison plot from a results file"
    )

    plot_parser.add_argument("json_file", help="Input results file, JSON or YAML")

    plot_parser.add_argument(
        "--output",
        "-o",
        default="comparison.pdf",
        help="Output plot filename (default: comparison.pdf)",
    )

    plot_parser.add_argument(
        "--collaboration",
        "--collab",
        choices=list(COLLABORATIONS),
        help="Apply mplhep collaboration style",
    )

    plot_parser.add_argument(
        "--layout", choices=LAYOUTS, help="Override layout mode from JSON"
    )

    plot_parser.add_argument("--xmin", type=float, help="Override x-axis minimum")

    plot_parser.add_argument("--xmax", type=float, help="Override x-axis maximum")

    plot_parser.add_argument(
        "--simulation",
        action="store_const",
        const=True,
        help='Add "Simulation" to the experiment label (with --collab/--experiment)',
    )

    plot_parser.add_argument(
        "--label",
        help='Experiment label text, e.g. "Preliminary" (with --collab/--experiment)',
    )

    plot_parser.add_argument(
        "--com",
        help="Centre-of-mass energy in TeV, e.g. 13.6 (with --collab/--experiment)",
    )

    plot_parser.add_argument(
        "--lumi",
        type=float,
        help="Luminosity in fb^-1 (with --collab/--experiment)",
    )

    plot_parser.add_argument(
        "--experiment", help='Experiment name for the label, e.g. "Belle II"'
    )

    plot_parser.add_argument(
        "--pull",
        nargs="?",
        const=True,
        metavar="REFERENCE",
        help="Add a pull panel, relative to a theory or result name, or a number "
        "(default: the only theory)",
    )

    plot_parser.add_argument(
        "--width",
        type=_width,
        help='Figure width in inches, or "single" or "double" column',
    )

    plot_parser.add_argument(
        "--font-size", type=_positive, help="Size of names and values (default: 13)"
    )

    plot_parser.add_argument(
        "--logx", action="store_const", const=True, help="Logarithmic x-axis"
    )

    return parser


def main() -> None:
    args = build_parser().parse_args()

    try:
        _dispatch(args)
    except (ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def _dispatch(args: argparse.Namespace) -> None:
    if args.command == "new_results":
        if os.path.exists(args.json_file):
            raise ValueError(f"{args.json_file} already exists.")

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
            simulation=args.simulation,
            label=args.label,
            com=args.com,
            lumi=args.lumi,
            experiment=args.experiment,
            pull=True if args.pull is not None else None,
            pull_reference=args.pull if isinstance(args.pull, str) else None,
            width=args.width,
            font_size=args.font_size,
            log_x=args.logx,
        )

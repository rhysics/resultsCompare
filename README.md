# resultsCompare

[![CI](https://github.com/rhysics/resultsCompare/actions/workflows/ci.yml/badge.svg)](https://github.com/rhysics/resultsCompare/actions/workflows/ci.yml)
[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](https://opensource.org/licenses/MIT)

A package for creating clean vertical comparison plots of different experimental results.

![Example comparison plot](docs/example_right.png)

## Installation

```bash
git clone https://github.com/rhysics/resultsCompare.git
cd resultsCompare
pip install .
```

The command is `resultsCompare`; `resultsComp` also works as a shorter alias.

## Quick start

```bash
# 1. Create a template, then fill in your results
resultsCompare new_results --json_file my_results.json

# 2. Plot them
resultsCompare plot my_results.json -o comparison.pdf

# 3. Optionally, keep only one group or subgroup
resultsCompare filter my_results.json --group "Example group" -o subset.json
```

## Plot options

```bash
resultsCompare plot my_results.json --layout outside --xmin 0.229 --xmax 0.234
resultsCompare plot my_results.json --collab CMS --label Preliminary --com 13.6 --lumi 138
resultsCompare plot my_results.json --collab ATLAS --simulation
```

`--collab` accepts `plothist` (style only), `CMS`, `ATLAS`, `LHCb`, `ALICE` and `DUNE`.
"Simulation", the energy and the luminosity appear only if you ask for them.

Run `resultsCompare plot --help` for the full list.

## JSON format

See [examples/example_results.json](examples/example_results.json). Its values are
made up for demonstration. Unknown keys are rejected, so that typos don't pass unnoticed
(`metadata` is the exception).

### `results` (at least one)

| Key | Required | Meaning |
|---|---|---|
| `name` | yes | Label on the plot |
| `order` | yes | Position, smallest at the top |
| `value` | yes | Central value |
| `uncertainties` | yes | `total` (required), `stat`, `syst` |
| `group`, `subgroup` | no | Used for ordering, separators and `filter` |
| `source` | no | DOI, arXiv number or other citation |
| `is_published` | no | `false` draws an open marker |
| `is_this_work` | no | `true` highlights the row |
| `style` | no | `color`, `marker` (matplotlib names) |

An uncertainty is either a number, or `{"plus": 0.2, "minus": 0.1}` for an asymmetric one.
Both are given as positive magnitudes.

### `theory` (optional)

Each entry needs `name`, `value` and `uncertainties.total`, and may have a `source` and a `style`:

| Style key | Values |
|---|---|
| `band` | `filled` (default), `hatched`, `dotted` |
| `color` | any matplotlib color |
| `alpha` | 0 to 1 |
| `label_position` | `top` (default), `inside` |

### `plot` (optional)

| Key | Default | Meaning |
|---|---|---|
| `layout` | `right` | `right`, `below`, `outside`, `outside_below` |
| `x_min`, `x_max` | from the data | Axis limits |
| `group_order`, `subgroup_order` | `[]` | Names to place first, in this order |
| `subgroup_separators` | `false` | Draw lines between subgroups |
| `precision` | from the uncertainty | Number of decimals |
| `show_breakdown` | `false` | Show stat and syst, with ticks marking stat |
| `show_source` | `false` | Print each result's `source` |
| `highlight_color` | `gold` | Color for "This Work"; `null` turns it off |
| `simulation`, `label`, `com`, `lumi` | off | Experiment label, used with `--collab` |

### `metadata` (optional)

`observable` is the x-axis label and `units` is appended to it.

## Examples

Both use [examples/example_results.json](examples/example_results.json).

Default layout:

```bash
resultsCompare plot examples/example_results.json -o comparison.png
```

![Default layout](docs/example_right.png)

Outside layout with a collaboration style:

```bash
resultsCompare plot examples/example_results.json --layout outside \
    --collab CMS --label Preliminary --com 13 -o comparison.png
```

![Outside layout with CMS style](docs/example_cms.png)

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src tests
black --check src tests
mypy
```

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

`--experiment "Belle II"` puts any name in the label, with or without `--collab`.

`--collab` accepts `plothist` (style only), `CMS`, `ATLAS`, `LHCb`, `ALICE` and `DUNE`.
"Simulation", the energy and the luminosity appear only if you ask for them.

Run `resultsCompare plot --help` for the full list.

## Tables

```bash
resultsCompare table examples/example_results.json              # print LaTeX
resultsCompare table examples/example_results.json -o table.tex -o table.md
```

The table holds the same entries in the same order and rounding as the plot, with a
column for each uncertainty source (`--no-breakdown` leaves them out) and for the
references. The LaTeX needs `\usepackage{booktabs}`. Unpublished results are marked
with an asterisk. From Python, use `make_table(source, format="markdown")`.

## Checking a file

```bash
resultsCompare check my_results.yaml
```

This validates the file without plotting and warns about likely mistakes: a `total`
that differs by more than 5% from its sources added in quadrature (ignore this one if
your sources are correlated), a zero total, a repeated name, or a group in the settings
that no result has.

## CSV input

A spreadsheet saved as CSV can be used wherever an input file is expected, as in
[examples/example_results.csv](examples/example_results.csv):

```bash
resultsCompare plot examples/example_results.csv --observable "Mixing angle" \
    -o comparison.pdf -o comparison.png
```

- One row per result, with a header row. `name` and `value` are needed, and `total`
  unless the row is a limit (`limit`, `cl`).
- Other recognised columns: `order`, `group`, `subgroup`, `source`, `is_this_work`,
  `is_published`, `show_breakdown`, `color` and `marker`. Without `order`, rows appear
  in the order written.
- **Any other column is an uncertainty source**, such as `stat` or `syst`. For
  asymmetric errors use `stat_plus` and `stat_minus`.
- CSV holds results only. For theory bands or plot settings, use JSON or YAML.
  `--observable` and `--units` name the x-axis.

## YAML and logarithmic axes

```bash
resultsCompare new_results --json_file my_results.yaml
resultsCompare plot examples/example_limits.yaml -o limits.png
```

![Limits on a logarithmic axis](docs/example_log.png)

On a log axis (`--logx` or `"log_x": true`) all values and limits must be above zero. An
error bar that reaches zero runs off the left edge. `filter` can convert between the two
formats, but it does not keep YAML comments.

## Figure size for papers

```bash
resultsCompare plot examples/example_results.json --width single -o column.pdf
resultsCompare plot examples/example_results.json --width 6 --font-size 9 -o custom.pdf
```

![Single-column figure](docs/example_single.png)

`--width` is the width of the saved figure: a number of inches, `single` (3.5 in, 8 pt) or
`double` (7 in, 10 pt). `--font-size` sets the size of names and values, and everything
else scales with it. If the text does not fit, you get a warning. The `below` layout needs
less width, and is the one to use for a single column with a pull panel.

## Colorblind-friendly colors and unpublished results

```bash
resultsCompare plot examples/example_results.json --colorblind -o comparison.png
```

`--colorblind` (or `"colorblind": true`) swaps color names such as `red`, `green` or
`tab:blue` for their counterparts in the Okabe-Ito palette, which stay distinct with
color vision deficiency. Hex colors are kept as written. Several theory bands that set
no `band` style also get different patterns.

Results with `is_published: false` are drawn open, and a key under the plot says so.
Change its text with `unpublished_label`, or set it to `""` to leave the key out.

## Several theory predictions

Add as many entries to `theory` as you like. Those without a `color` get different ones,
and crowded labels are stacked. With many or overlapping bands, set
`"theory_legend": true` in `plot` to list them with their values under the plot instead.
Different `band` styles help to tell overlapping bands apart.

```bash
resultsCompare plot examples/example_theory.json -o theory.png
```

![Several theory predictions](docs/example_theory.png)

A pull panel then needs to know which one to use, for example `--pull "Prediction A"`.

## Pull panel

```bash
resultsCompare plot examples/example_results.json --pull -o pulls.png
```

![Pull panel](docs/example_pull.png)

A pull is (result − reference) / uncertainty of the result, on the side facing the
reference. `pull_reference_error` adds the reference's uncertainty in quadrature, which
assumes the two are independent. Limits have no pull.

## Python

```python
import matplotlib.pyplot as plt
from resultsCompare import plot_comparison

# A new figure. The source is a JSON file or a dict laid out like one,
# and any "plot" setting can be passed as a keyword.
result = plot_comparison("examples/example_results.json", pull=True, layout="below")
result.figure.savefig("comparison.pdf", bbox_inches="tight")

# Inside your own figure. Pass pull_ax as well if you want pulls.
fig, (left, right) = plt.subplots(1, 2, figsize=(16, 6))
plot_comparison("examples/example_results.json", ax=left)
```

With your own axes, their size is kept, and you get a warning if the text does not fit.
`load_results` returns the validated data without drawing it. For a collaboration style
throughout, including the frame and ticks, create and save the figure inside
`plt.style.context(mplhep.style.CMS)`.

## File format

Files are JSON, or YAML if named `.yaml` or `.yml`. Both have the same structure.
See [examples/example_results.json](examples/example_results.json), or the same plot in
[YAML](examples/example_results.yaml). The values are made up for demonstration. Unknown keys are rejected, so that typos don't pass unnoticed
(`metadata` is the exception).

### `results` (at least one)

| Key | Required | Meaning |
|---|---|---|
| `name` | yes | Label on the plot |
| `order` | yes | Position, smallest at the top |
| `value` | yes | Central value |
| `uncertainties` | unless a limit | `total` (required) and any named sources |
| `limit`, `cl` | no | `upper` or `lower`, with its confidence level in percent |
| `group`, `subgroup` | no | Used for ordering, separators and `filter` |
| `source` | no | DOI, arXiv number or other citation |
| `is_published` | no | `false` draws an open marker |
| `is_this_work` | no | `true` highlights the row |
| `show_breakdown` | no | Overrides the `plot` setting for this result |
| `style` | no | `color`, `marker` (matplotlib names) |

An uncertainty is either a number, or `{"plus": 0.2, "minus": 0.1}` for an asymmetric one.
Both are given as positive magnitudes.

### Uncertainty breakdown

Besides `total`, add whatever sources you like. They are listed in the order written:

```json
"uncertainties": {"total": 0.00031, "stat": 0.00020, "syst": 0.00021, "theory": 0.00011}
```

The sources are listed under the value and total when `show_breakdown` is on and there are at
least two. It can be set for the whole plot or for single results. `total` is always what
the error bar shows, and it is not checked against the sources. Ticks on the bar mark `stat`.

### Limits

For a limit, `value` is the limit itself and there are no `uncertainties`:

```json
{"name": "Experiment A", "order": 10, "value": 8e-8, "limit": "upper", "cl": 95}
```

The arrow points towards the allowed values. An unpublished limit has an open arrowhead.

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
| `group_headings` | `false` | Write a heading above each group |
| `groups` | `{}` | Per group: heading `label`, and default `color` and `marker` |
| `precision` | from the uncertainty | Number of decimals |
| `show_breakdown` | `false` | Show the uncertainty sources |
| `show_source` | `false` | Print each result's `source` |
| `highlight_color` | `gold` | Color for "This Work"; `null` turns it off |
| `experiment` | the collaboration | Any experiment name for the label |
| `simulation`, `label`, `com`, `lumi` | off | Details of the experiment label |
| `width` | 8 in, widened to fit | Inches, `single` or `double` column |
| `font_size` | `13` | Size of names and values; the rest scales with it |
| `row_height` | from the text | Height of a row in inches |
| `log_x` | `false` | Logarithmic x-axis |
| `theory_legend` | `false` | List theory bands in a legend instead of labelling them |
| `colorblind` | `false` | Use colorblind-friendly colors |
| `unpublished_label` | `Not published` | Key for open markers; `""` leaves it out |
| `pull` | `false` | Add a pull panel |
| `pull_reference` | the only theory | A theory or result name, or a number |
| `pull_reference_error` | `false` | Add the reference's uncertainty in quadrature |

### `metadata` (optional)

`observable` is the x-axis label and `units` is appended to it.

## Examples

The first two use [examples/example_results.json](examples/example_results.json).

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

Any experiment name, here Belle II and FCC, using the same made-up values:

```bash
resultsCompare plot examples/example_results.json \
    --experiment "Belle II" --simulation --com "10.58 GeV" -o belle2.png
```

![Belle II label](docs/example_belle2.png)

```bash
resultsCompare plot examples/example_results.json \
    --experiment "FCC-ee" --simulation --com "91.2 GeV" -o fcc.png
```

![FCC label](docs/example_fcc.png)

Upper limits, from [examples/example_limits.json](examples/example_limits.json):

```bash
resultsCompare plot examples/example_limits.json -o limits.png
```

![Upper limits](docs/example_limits.png)

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src tests
black --check src tests
mypy
```

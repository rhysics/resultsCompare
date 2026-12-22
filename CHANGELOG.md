# Changelog

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.5.0] - 2026-12-21

### Added

- Figure size and fonts: `width` (`--width`), `font_size` (`--font-size`) and `row_height`.
- Logarithmic x-axis, with `log_x` or `--logx`.
- `colorblind` setting and `--colorblind`.
- A key under the plot explaining the open markers of unpublished results, on by
  default. `unpublished_label` changes or removes it.
- `resultsCompare --version`.
- A `py.typed` marker, so type checkers use the package's type hints.
- `table` command and `make_table`, for LaTeX and Markdown tables.
- `check` command, warning about likely mistakes in a results file.
- `plot -o` can be repeated to save several formats.
- CSV input, with `--observable` and `--units` to name the x-axis.
- YAML files, for input, `new_results` and `filter`. `pyyaml` is a new dependency.
- Upper and lower limits, using the `limit` and `cl` keys.
- Any named uncertainty source next to `total`, and a per-result `show_breakdown`.
- Group headings (`group_headings`) and per-group label, color and marker (`groups`).
- A Python API, `plot_comparison` and `load_results`, which can draw on your own axes.
- Any experiment name in the label, with `experiment` or `--experiment`.
- A pull panel, with `pull` or `--pull`.
- `theory_legend`, different default colors for several theory bands, and headroom for
  stacked theory labels.

### Changed

- Very small and very large numbers are written with a power of ten.
- A breakdown is listed under the value and total, when there are at least two sources;
  `stat` and `syst` are no longer specifically required.

### Fixed

- CI could not set up Python 3.9 on the latest Ubuntu runner.

## [0.4.0] - 2026-12-21

### Added

- `plot` options `--simulation`, `--label`, `--com` and `--lumi`, with matching `plot` settings.
- `plot` settings `subgroup_separators`, `precision`, `show_breakdown`, `show_source` and
  `highlight_color`.
- Automatic x-axis limits when `x_min` or `x_max` is not given.
- Hatched and dotted theory bands, and theory labels at the top or inside the plot.
- A warning when a result falls outside the x-axis range.
- Tests, a GitHub Actions workflow, an example results file and example plots.

### Changed

- "Simulation" no longer appears in experiment labels unless requested. The energy and
  luminosity are also shown only when given.
- The number of decimals follows the uncertainty instead of always being five.
- `group_order`, `subgroup_order`, `units` and `is_this_work` now affect the plot.
- **Breaking:** the Python module is now `resultsCompare` instead of `resultsComp`, matching
  the package and repository. The command is also `resultsCompare`, and `resultsComp` still
  works as an alias. Reinstall the package after upgrading.
- **Breaking:** unknown keys, negative uncertainties and invalid styles or plot settings are
  now rejected.
- Errors are reported as a one-line `Error:` message (or a validation summary) instead of a
  traceback.
- `pydantic` is now a required dependency, and the `schema` extra has been removed.
- `mplhep` 1.1 or later is required.

### Fixed

- Every command failed on Python 3.9.
- A fresh install failed because `pydantic` was missing.
- Plotting a new template failed with `KeyError: 'x_min'`.
- `filter` wrote files that could not be loaded again. Files written by earlier versions
  need to be regenerated from the original data.
- `--collab LHCb`, `plothist` and `DUNE` crashed.
- A `style` with only some keys set could crash or draw an opaque theory band.

## [0.3.0] - 2026-01-27

### Added

- `plot` command.
- `filter` command to select results by group or subgroup.

## [0.2.1] - 2026-01-27

### Added

- Option to override the layout set in the JSON file.

## [0.2.0] - 2026-01-27

### Added

- `new_results` command to create a template file.
- JSON loading and validation.
- Vertical comparison plots.

## [0.1.0] - 2026-01-26

### Added

- Initial package metadata and README.

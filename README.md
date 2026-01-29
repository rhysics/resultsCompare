# resultsComp

[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/release/python-390/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](https://opensource.org/licenses/MIT)

A package for creating clean vertical comparison plots of different experimental results.

Results are accessed from a json file containing the following mandatory information per entry / result key

- Name associated with result (label for plot)
- Result central value
- Total uncertainty

with the following supplemental information

- Source of result (doi, arxiv, citation, ect)
- Grouping (to group results from different scenarios (such as grouping LEP, Tevatron, and LHC results))
- Flag for  un published result (ie result shown at conference but not yet published)
- Flag for "This Work"
- Asymmetric uncertainties
- Flag to use asymmetric uncertainties
- pyplot color
- pyplot marker

In addition the json can include information for one or more "theoretical" predictions

- Theory name (band label)
- Theory result
- Theory uncertainty
- Band style (filled, hashed, dotted, ect)
- Band color
- Band label position (top, inside)


The package contains multiple different layouts for the plot, see the [Examples](#examples) section below for details.

## Quick Start

To make an results json file with empty fields to be filled with the relevant results run

`resultsComp new_results --json_file my_results.json`

This will create a json file `my_results.json` in the current directory.


## Examples

Here are example plots using the package using results the [CMS measurement of the weak mixing angle](https://doi.org/10.1016/j.physletb.2025.139526).


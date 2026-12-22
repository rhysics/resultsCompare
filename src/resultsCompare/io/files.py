"""Reading and writing results files: JSON, or by extension YAML or CSV (input)."""

import json
from pathlib import Path
from typing import Any, Union

import yaml

from resultsCompare.io.csv_reader import read_csv

YAML_SUFFIXES = (".yaml", ".yml")


def is_yaml(path: Union[str, Path]) -> bool:
    return Path(path).suffix.lower() in YAML_SUFFIXES


def read_data(path: Path) -> Any:
    if Path(path).suffix.lower() == ".csv":
        return read_csv(path)
    with open(path, encoding="utf-8") as f:
        try:
            return yaml.safe_load(f) if is_yaml(path) else json.load(f)
        except (yaml.YAMLError, json.JSONDecodeError) as e:
            kind = "YAML" if is_yaml(path) else "JSON"
            raise ValueError(f"{path} is not valid {kind}: {e}") from e


def write_data(data: Any, path: Union[str, Path]) -> None:
    if Path(path).suffix.lower() == ".csv":
        raise ValueError("CSV is read only: write to a .json or .yaml file")
    with open(path, "w", encoding="utf-8") as f:
        if is_yaml(path):
            yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)
        else:
            # default=str: YAML input may hold dates, which JSON has no type for
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)

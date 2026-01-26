# src/resultsComp/io/json_writer.py

import json

def write_empty_results_file(filename: str) -> None:
    """
    Write a template results JSON file for the user to fill in.
    """

    template = {
        "metadata": {
            "observable": "Observable name",
            "units": "",
            "description": "Short description of the comparison"
        },
        "results": [
            {
                "name": "Example result",
                "order": 10,
                "value": 0.0,
                "uncertainties": {
                    "total": 0.0,
                    "stat": None,
                    "syst": None
                },
                "group": "Example group",
                "subgroup": "Example subgroup",
                "source": "doi / arXiv / internal note",
                "is_published": True,
                "is_this_work": False,
                "style": {
                    "color": "black",
                    "marker": "o"
                }
            }
        ],
        "theory": [
            {
                "name": "Example theory",
                "value": 0.0,
                "uncertainties": {
                    "total": 0.0
                },
                "style": {
                    "band": "filled",
                    "color": "gray",
                    "alpha": 0.3,
                    "label_position": "inside"
                }
            }
        ],
        "plot": {
            "layout": "right",
            "group_order": [],
            "subgroup_order": []
        }
    }

    with open(filename, "w") as f:
        json.dump(template, f, indent=2)

"""Print a metadata-only report for one LTspice schematic without opening dependencies."""

import argparse
import json
from pathlib import Path

from circuit2dsp.ltspice_asc_inventory import MAX_BYTES, inventory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schematic", type=Path)
    args = parser.parse_args()
    try:
        with args.schematic.open("rb") as source:
            report = inventory(source.read(MAX_BYTES + 1))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(report, indent=2))

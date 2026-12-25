"""Print a metadata-only report for one LTspice schematic without opening dependencies."""

import argparse
import json
from pathlib import Path

from circuit2dsp.ltspice_asc_inventory import MAX_BYTES, inventory
from circuit2dsp.ltspice_asy_inventory import compare_symbols


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schematic", type=Path)
    parser.add_argument("--symbol", metavar=("DRAWING_NAME", "FILE"), nargs=2, action="append", default=[],
                        help="read exactly this supplied symbol definition, without resolving references")
    args = parser.parse_args()
    try:
        with args.schematic.open("rb") as source:
            report = inventory(source.read(MAX_BYTES + 1))
        if args.symbol:
            if len(args.symbol) > 32 or len({name for name, _ in args.symbol}) != len(args.symbol):
                raise ValueError("Supply each drawing symbol name at most once, up to 32 names.")
            supplied = {}
            for name, path in args.symbol:
                if name not in report["symbol_counts"]:
                    raise ValueError(f"Supplied symbol name does not occur in the drawing: {name!r}")
                with Path(path).open("rb") as symbol:
                    supplied[name] = symbol.read(MAX_BYTES + 1)
            report["symbol_inspection"] = compare_symbols(report, supplied)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(report, indent=2))

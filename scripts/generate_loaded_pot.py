"""Generate an explicit fixed, loaded linear potentiometer for Studio."""
import argparse
from decimal import Decimal
from pathlib import Path
import re

_NUMBER = re.compile(r"[0-9]{1,8}(?:\.[0-9]{1,6})?", re.ASCII)


def decimal_argument(text):
    if not _NUMBER.fullmatch(text):
        raise argparse.ArgumentTypeError("use a plain decimal with at most six fractional digits")
    return Decimal(text)


def literal(value):
    digits = format(value, "f")
    return digits.rstrip("0").rstrip(".") if "." in digits else digits


def divider_netlist(position_percent, source, track, load):
    for name, value in (("source", source), ("track", track), ("load", load)):
        if not value.is_finite() or not 1 <= value <= 10_000_000:
            raise ValueError(f"{name} resistance must be between 1 and 10000000 ohms")
    if not position_percent.is_finite() or not 0 <= position_percent <= 100:
        raise ValueError("position must be between 0 and 100 percent")
    if position_percent == 0:
        raise ValueError("at 0% the wiper is ground: silent, without a distinct Studio output")
    lower = track * position_percent / 100
    upper = track - lower
    if lower < 1 or 0 < upper < 1:
        raise ValueError("a nonzero track segment must be at least 1 ohm; no rounding to a short")

    rows = [".netlist", "* Fixed linear potentiometer; position measured from ground",
            f"* position_percent={literal(position_percent)} source_ohms={literal(source)} "
            f"track_ohms={literal(track)} load_ohms={literal(load)}",
            "* in is before source resistance; out is the wiper; 0 is return"]
    if upper == 0:
        rows.extend((f"R1 in out {literal(source)}", f"R2 out 0 {literal(track)}",
                     f"R3 out 0 {literal(load)}"))
    else:
        rows.extend((f"R1 in top {literal(source)}", f"R2 top out {literal(upper)}",
                     f"R3 out 0 {literal(lower)}", f"R4 out 0 {literal(load)}"))
    return "\n".join((*rows, ".end", ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--position-percent", type=decimal_argument, required=True,
                        help="linear position from ground; 100 is the top connection")
    for parameter in ("source", "track", "load"):
        parser.add_argument(f"--{parameter}-ohms", type=decimal_argument, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new output file ending in .cir")
    args = parser.parse_args()
    try:
        if args.out.suffix.lower() != ".cir":
            raise ValueError("output name must end in .cir")
        text = divider_netlist(args.position_percent, args.source_ohms,
                               args.track_ohms, args.load_ohms)
        # Exclusive creation rejects existing files, directories and symlinks.
        with args.out.open("xb") as output:
            output.write(text.encode("ascii"))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()

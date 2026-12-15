"""Measure op-amp candidates on degraded rasters of the audited BMC011 page."""
import argparse
from contextlib import closing
import math
from pathlib import Path
import sys

from PIL import Image
from pypdfium2 import PdfDocument

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from circuit2dsp.scan_terminals import find_opamp_terminals

# Pixel marks on the 954 x 1350 rendering, checked against page 3.
PINS = (
    ((282, 300), (282, 336), (338, 320)),  # IC9A
    ((282, 497), (282, 533), (338, 515)),  # IC9B
    ((324, 796), (324, 829), (385, 813)),  # IC1A
    ((651, 796), (651, 827), (712, 812)),  # IC1B
    ((634, 988), (634, 1024), (697, 1005)),  # IC1D
    ((323, 1003), (323, 1036), (385, 1020)),  # IC1C
)
LABELS = ("upper", "lower", "output")


def expected_pins(width, height, angle):
    theta = math.radians(angle)
    transform = complex(math.cos(theta), -math.sin(theta))
    center = complex(width / 2, height / 2)
    return [
        [
            (complex(x / 954 * width, y / 1350 * height) - center) * transform + center
            for x, y in symbol
        ]
        for symbol in PINS
    ]


def run(pdf):
    failed = 0
    with PdfDocument(pdf) as document:
        with closing(document[2]) as page:
            for dpi in (96, 72):
                with closing(page.render(scale=dpi / 72)) as bitmap:
                    original = bitmap.to_pil().convert("L")
                for angle in (0, -1, 1):
                    for contrast in (1, 0.7):
                        scan = Image.blend(Image.new("L", original.size, 255), original, contrast)
                        scan = scan.rotate(angle, resample=Image.Resampling.BICUBIC, fillcolor=255)
                        width, height = scan.size
                        symbols = find_opamp_terminals(scan)
                        matched = 0
                        total = sum(len(symbol["terminals"]) for symbol in symbols)
                        for expected in expected_pins(width, height, angle):
                            for name, point in zip(LABELS, expected):
                                if any(
                                    name in symbol["terminals"]
                                    and abs(complex(symbol["terminals"][name][0] * width,
                                                    symbol["terminals"][name][1] * height) - point) <= 5
                                    for symbol in symbols
                                ):
                                    matched += 1
                        print(f"{dpi} DPI · {angle:+}° · contrast {contrast:.0%}: "
                              f"{matched}/18 matched, {len(symbols)} symbols, {total - matched} unmatched candidates")
                        if matched != 18 or len(symbols) != 6 or total != 18:
                            failed += 1
    if failed:
        raise SystemExit(f"{failed} scan cases disagreed with the terminal annotations.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    run(parser.parse_args().pdf)

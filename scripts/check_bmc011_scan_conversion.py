"""Check the nominal BMC011 color-scan converter and edited-sheet rejection."""
import argparse
from contextlib import closing
from io import BytesIO
from pathlib import Path
import sys

from PIL import Image, ImageDraw
from pypdfium2 import PdfDocument

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from circuit2dsp.bmc011_scan import SIZE, audited_deck, read_scan


def encode(image, fmt, dpi):
    output = BytesIO()
    image.save(output, fmt, resolution=dpi, quality=98)
    return output.getvalue()


def check(pdf_path, output):
    with PdfDocument(pdf_path) as pdf, closing(pdf[2]) as page:
        for dpi in (72, 96):
            with closing(page.render(scale=dpi / 72)) as bitmap:
                image = bitmap.to_pil().convert("RGB")
            for angle in (-1, 0, 1):
                scan = image.rotate(angle, resample=Image.Resampling.BICUBIC, fillcolor="white")
                for fmt in ("PNG", "PDF", "JPEG"):
                    data = encode(scan, fmt, dpi)
                    assert read_scan(data) == audited_deck(), (dpi, angle, fmt)
                    if output and (dpi, angle, fmt) == (96, -1, "PDF"):
                        output.write_bytes(data)
            print(f"{dpi} DPI: nominal deck matched for PNG, JPEG and raster PDF at 0° and ±1°.")
        with closing(page.render(scale=2)) as bitmap:
            source = bitmap.to_pil().convert("RGB").resize(SIZE)

    for name, box, color in (
        ("open cell-input branch", (180, 362, 189, 371), "white"),
        ("short between IN and inverted-input summing node", (196, 303, 256, 309), "#00aa00"),
        ("missing comparator polarity glyph", (328, 792, 337, 801), "white"),
        ("missing DRY value", (298, 257, 326, 272), "white"),
    ):
        altered = source.copy()
        ImageDraw.Draw(altered).rectangle(box, fill=color)
        assert read_scan(encode(altered, "PNG", 144)) is None, name
        print(f"Rejected: {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--studio-fixture", type=Path)
    args = parser.parse_args()
    check(args.pdf, args.studio_fixture)

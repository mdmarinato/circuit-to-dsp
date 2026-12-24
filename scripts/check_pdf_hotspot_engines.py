"""Rehearse the frozen KiCad PDF hotspot bench. Only run on trusted local exports."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from pypdf import PdfReader


def expected_rows(pdf, xml):
    """Use Poppler for sheet identity and pypdf for PDF annotation objects."""
    text = subprocess.check_output(
        ["pdftotext", "-layout", str(pdf), "-"], text=True, timeout=15
    ).split("\f")
    if text[-1] == "":
        text.pop()
    pages = PdfReader(pdf, strict=True).pages
    paths = {}
    hits = defaultdict(set)
    if len(text) != len(pages):
        raise ValueError("PDF engines disagree on page count")
    for number, (page, printed) in enumerate(zip(pages, text, strict=True), 1):
        paths_on_page = re.findall(r"(?:^|[ \t]{2,})Sheet: (/[^\r\n]*)$", printed, re.MULTILINE)
        if len(paths_on_page) != 1:
            raise ValueError("Expected a single printed path per page")
        path = paths_on_page[0].strip()
        if path in paths:
            raise ValueError("Unexpected duplicate path in frozen exports")
        paths[path] = number
        if page.rotation or page.cropbox != page.mediabox or tuple(page.mediabox[:2]) != (0, 0):
            raise ValueError("Expected the frozen unrotated, uncropped page profile")
        for ref in page.get("/Annots", []):
            annotation = ref.get_object()
            action = annotation.get("/A", {})
            if annotation.get("/Subtype") != "/Link" or action.get("/S") != "/JavaScript":
                continue
            # Read, never execute. Parse rows with JSON, not the product parser.
            raw = action["/JS"].original_bytes.decode("utf-8")
            if not raw.startswith("ShM(") or not raw.endswith(");"):
                continue
            rows = json.loads(re.sub(r",\s*\]$", "]", raw[4:-2]))
            if rows and all(len(row) == 2 and re.fullmatch(r"Show Page [0-9]+", row[0])
                            and re.fullmatch(r"#[0-9]+", row[1]) for row in rows):
                continue
            fields = {}
            for row in rows:
                key, value = row[0].split(" = ", 1)
                if key in fields:
                    raise ValueError("Unexpected duplicate property")
                fields[key] = value
            x0, y0, x1, y1 = map(float, annotation["/Rect"])
            width, height = map(float, page.mediabox[2:])
            if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
                raise ValueError("Unexpected rectangle outside frozen page profile")
            box = tuple(round(v, 3) for v in (x0, height - y1, x1, height - y0))
            for key in ("Value", "Footprint"):
                if key in fields:
                    hits[path, fields["Reference"], key].add((fields[key], box))

    root = ET.parse(xml).getroot()
    wanted = {}
    for component in root.findall("./components/comp"):
        path = component.find("sheetpath").get("names")
        ref = component.get("ref")
        for key in ("Value", "Footprint"):
            value = component.findtext(key.lower())
            if not value:
                continue
            sources = hits[path, ref, key]
            unique = {v for v, _ in sources}
            matches = sorted(box for v, box in sources if v == value)
            status = ("ambiguous" if len(unique) > 1 else "matched" if matches
                      else "mismatch" if unique else "missing")
            wanted[path, ref, key] = (status, paths.get(path), matches if status == "matched" else [])
    missing = sorted({p.get("name") for p in root.findall("./design/sheet")} - paths.keys())
    return paths, missing, wanted


def check(directory, design, *, sheets, omit_middle=False):
    xml = directory / f"{design}.xml"
    results = {}
    clean_rows = None
    clean_paths = None
    variants = [("clean", ""), ("no_popups", "-no-popups")]
    if omit_middle:
        variants.append(("no_middle", "-no-middle"))
    for variant, suffix in variants:
        pdf = directory / f"{design}{suffix}.pdf"
        paths, missing, wanted = expected_rows(pdf, xml)
        result = json.loads(subprocess.check_output(
            [sys.executable, "-m", "circuit2dsp.pdf_field_compare", str(pdf), str(xml)],
            text=True, timeout=30,
        ))
        assert result["connectivity_verified"] is False and result["export_ready"] is False
        assert result["sheet_paths_seen"] == sorted(paths) and result["missing_sheet_paths"] == missing
        actual = {(r["sheet"], r["ref"], r["field"]):
                  (r["status"], r["page"], list(map(tuple, r["boxes"]))) for r in result["fields"]}
        assert len(actual) == len(result["fields"])
        disagreements = [k for k in sorted(actual.keys() | wanted.keys()) if actual.get(k) != wanted.get(k)]
        assert not disagreements, (design, variant, disagreements[:10])
        counts = result["counts"]
        assert not result["sheet_problems"] and not counts["ambiguous"] and not counts["mismatch"]
        if variant == "clean":
            assert not missing and len(paths) == sheets
            assert actual and counts["matched"] >= .8 * len(actual)
            clean_rows, clean_paths = actual, paths
        elif variant == "no_popups":
            assert paths == clean_paths and not missing and counts["matched"] == 0
        else:
            removed, = [k for k, page in clean_paths.items() if page == 2]
            assert missing == [removed] and len(paths) == 2
            for k, (status, number, boxes) in clean_rows.items():
                promised = ("missing", None, []) if k[0] == removed else (status, number - (number > 2), boxes)
                assert actual[k] == promised, (design, variant, k)
        results[variant] = dict(counts=counts, pages=paths, missing_sheets=missing,
                                compared_rows=len(actual), pdf_sha256=result["pdf_sha256"],
                                xml_sha256=result["xml_sha256"])
    return results


def main():
    if not __debug__:
        raise SystemExit("Run the validation without Python optimization.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path)
    parser.add_argument("--europi", action="store_true", help="run only the EuroPi surface-mount bench")
    args = parser.parse_args()
    if args.europi:
        result = {"europi": check(args.exports, "europi", sheets=1)}
    else:
        result = {design: check(args.exports, design, sheets=3, omit_middle=True)
                  for design in ("complex_hierarchy", "flat_hierarchy")}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

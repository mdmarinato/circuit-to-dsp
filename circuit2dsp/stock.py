"""Compare reviewed inventory with one Studio model at a time."""

from collections import Counter
from decimal import Decimal
from io import BytesIO
import re
import subprocess

from circuit2dsp.circuit_catalog import load_record, studio_records
from circuit2dsp.circuit_graph import SCALE, normalize_literal, parse_netlist


def part_key(kind, value):
    kind = kind.lower()
    if kind in {"ic", "d"} and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,31}", value):
        return kind, value.upper()
    if kind not in {"r", "c", "l", "vr"} or len(value) > 24:
        raise ValueError("Use R, C, L, VR, IC or D and a short value.")
    if kind in {"r", "vr"}:
        if re.fullmatch(r"[0-9]+[Rr]", value):
            value = value[:-1]
        elif re.fullmatch(r"[Rr][0-9]+", value):
            value = "0." + value[1:]
    if value.endswith("M"):
        raise ValueError("Use meg for mega or m for milli.")
    token = normalize_literal(value, kind)
    match = re.fullmatch(r"([0-9]+(?:\.[0-9]*)?|\.[0-9]+)(meg|[gkmunp]?)", token)
    if not match or Decimal(match[1]) <= 0:
        raise ValueError("Expected a positive component value.")
    return kind, Decimal(match[1]) * Decimal(str(SCALE[match[2]]))


def inventory(text):
    counts = Counter()
    for number, line in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        if not line.strip():
            continue
        separator = ";" if ";" in line else "," if "," in line else None
        fields = [field.strip() for field in line.split(separator)]
        if [f.lower() for f in fields] == ["type", "value", "qty"]:
            continue
        if len(fields) != 3 or not re.fullmatch(r"[1-9][0-9]{0,5}", fields[2]):
            raise ValueError(f"Line {number}: use type, value, quantity (1–999999).")
        try:
            counts[part_key(*fields[:2])] += int(fields[2])
        except ValueError as exc:
            raise ValueError(f"Line {number}: {exc}") from exc
    if not counts:
        raise ValueError("Enter at least one component.")
    return counts


def requirements(item):
    curated = load_record(item["id"]).get("stock")
    if curated:
        return [(k, v) for k, v, qty in curated["parts"] for _ in range(qty)], curated["note"]
    if not item.get("netlist"):
        return [], "No parts list available."
    parts, unknown = [], []
    for component in parse_netlist(item["netlist"])["components"]:
        if component["kind"] in {"r", "c", "l", "vr"}:
            parts.append((component["kind"], component["literal"]))
        else:
            unknown.append(component["id"].upper())
    if item["mode"] == "instrument":
        return parts, "Modeled branch only, including load. Full instrument parts unknown."
    if unknown:
        return parts, "Physical parts unspecified for " + ", ".join(unknown) + "."
    return parts, ""


def plan(text):
    stock = inventory(text)
    results = []
    for item in studio_records():
        parts, note = requirements(item)
        names, needs = {}, Counter()
        for kind, value in parts:
            key = part_key(kind, value)
            names[key] = f"{kind.upper()} {value}"
            needs[key] += 1
        missing = needs - stock
        results.append(dict(id=item["id"], note=note, missing=missing.total(),
                            parts=[dict(name=names[key], need=count, have=stock[key], short=missing[key])
                                   for key, count in needs.items()]))
    return sorted(results, key=lambda r: (not r["parts"], bool(r["note"]), r["missing"]))


def _photo(data):
    from PIL import Image, ImageOps
    try:
        with Image.open(BytesIO(data), formats=("JPEG", "PNG")) as image:
            if image.width * image.height > 16_000_000:
                raise ValueError("Use a photo up to 16 megapixels.")
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((2200, 2200))
            return image
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Use a readable JPEG or PNG.") from exc


def identify_part(data, mode):
    """One crop, one user-selected interpretation. Never infer quantities."""
    if mode not in {"bands", "chip", "smd", "capacitor"}:
        raise ValueError("Select a component type.")
    image = _photo(data)
    if mode == "bands":
        from circuit2dsp.stock_bands import read_bands
        candidates = read_bands(image)
    else:
        from circuit2dsp.stock_markings import read_markings
        candidates = read_markings(image, mode)
    for candidate in candidates:
        part_key(candidate["kind"], candidate["value"])
    return candidates


def read_photo(data):
    """Return untrusted draft text only. Never count OCR output automatically."""
    buffer = BytesIO()
    _photo(data).convert("L").save(buffer, "PNG")
    try:
        result = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "6"],
                                input=buffer.getvalue(), capture_output=True, timeout=10, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("OCR unavailable. Check Tesseract or enter the list manually.") from exc
    draft = result.stdout.decode().strip()
    if not draft or len(result.stdout) > 65536:
        raise ValueError("Crop the photo to a clear, printed parts list or enter it manually.")
    return draft

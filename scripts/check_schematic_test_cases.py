"""Validate and query the curated schematic test inventory without network access."""
import argparse
import gzip
import io
import zlib
from hashlib import sha256
from collections import Counter
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
STATES = {"known_profile", "observed_review", "observed_blocked", "observed_dc", "observed_measurement", "planned"}
FORMATS = {"pdf", "image", "photo", "archive", "kicad_schematic", "legacy_schematic", "xml_evidence",
           "diptrace_schematic", "cad_project", "text_netlist", "circuitjs", "project_page",
           "spice_model", "firmware_source", "firmware_binary", "measurement_data"}


# Historical standalone gzip receipts predate the compact-summary convention.
# Keep their exact bytes and do not silently convert them to the new format.
LEGACY_PACKED = {
    "database/source-revision-audits/len-audiout-coherent-discrete-290.json.gz":
        "4bd0c9f03a29792f23d1735415608440d638c47e7b1b307296cc38957e0206c2",
    "database/source-revision-audits/len-audiout-nominal-rate-296.json.gz":
        "3c6179451163b86da666aa47785aad5c461091ce6136b361ed7da6f31f3e9b97",
    "database/source-revision-audits/len-audiout-minimax-297.json.gz":
        "8a8daddbcdaca94532696a9eb2d10b728c0e7cb49120f0455b242220694be8d9",
}
PACKED_SUMMARY_LIMIT = 65536
PACKED_ARCHIVE_LIMIT = 4 * 1024 * 1024
PACKED_RAW_LIMIT = 16 * 1024 * 1024
PACKED_FIELDS = {"full_receipt_path", "full_receipt_uncompressed_sha256",
                 "full_receipt_gzip_sha256", "row_count"}


def validate_packed_evidence(refs, root, identifier):
    """Require the full row archive whenever a compact receipt is linked."""
    refs = set(refs)
    summaries = set()
    for ref in refs:
        if ref in LEGACY_PACKED:
            if sha256((root / ref).read_bytes()).hexdigest() != LEGACY_PACKED[ref]:
                raise ValueError(f"Historical packed receipt differs in {identifier}.")
        elif ref.endswith(".json.gz"):
            summaries.add(ref[:-3])
        elif ref.endswith(".json"):
            p = root / ref
            if (root / (ref + ".gz")).is_file():
                summaries.add(ref)
            elif p.stat().st_size <= PACKED_SUMMARY_LIMIT:
                # Only compact summary candidates need parsing, not every
                # multi-megabyte numerical receipt.
                if b'"full_receipt_path"' in p.read_bytes():
                    summaries.add(ref)
    for ref in summaries:
        packed_ref = ref + ".gz"
        if ref not in refs or packed_ref not in refs:
            raise ValueError(f"Missing linked packed receipt pair in {identifier}.")
        p, z = root / ref, root / packed_ref
        if p.stat().st_size > PACKED_SUMMARY_LIMIT or z.stat().st_size > PACKED_ARCHIVE_LIMIT:
            raise ValueError(f"Packed receipt exceeds reviewed bounds in {identifier}.")
        try:
            summary = json.loads(p.read_bytes())
            packed = z.read_bytes()
            if not isinstance(summary, dict) or not PACKED_FIELDS <= summary.keys():
                raise ValueError("Missing packed receipt metadata.")
            if summary["full_receipt_path"] != packed_ref:
                raise ValueError("Packed receipt path differs.")
            if sha256(packed).hexdigest() != summary["full_receipt_gzip_sha256"]:
                raise ValueError("Compressed receipt SHA-256 differs.")
            with gzip.GzipFile(fileobj=io.BytesIO(packed), mode="rb") as stream:
                raw = stream.read(PACKED_RAW_LIMIT + 1)
            if len(raw) > PACKED_RAW_LIMIT or sha256(raw).hexdigest() != summary["full_receipt_uncompressed_sha256"]:
                raise ValueError("Uncompressed receipt SHA-256 differs or exceeds bounds.")
            full = json.loads(raw)
            if (not isinstance(full,dict) or not isinstance(full.get("rows"),list)
                    or type(summary["row_count"]) is not int or summary["row_count"] != len(full["rows"])):
                raise ValueError("Packed receipt row count differs.")
            if ({k:v for k,v in full.items() if k != "rows"} !=
                    {k:v for k,v in summary.items() if k not in PACKED_FIELDS}):
                raise ValueError("Packed receipt summary differs.")
        except (OSError, EOFError, UnicodeError, ValueError, zlib.error) as error:
            raise ValueError(f"Invalid packed evidence in {identifier}: {error}") from error


def validate(catalog, source_ids, root=ROOT):
    if catalog.get("schema_version") != 1 or not catalog.get("assets_policy"):
        raise ValueError("Invalid schematic test inventory metadata.")
    seen, coverage = set(), set()
    for case in catalog.get("cases", []):
        identifier, source = case.get("id", ""), case.get("source_id")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", identifier) or identifier in seen:
            raise ValueError(f"Invalid or duplicate test case: {identifier!r}.")
        if source not in source_ids or case.get("state") not in STATES:
            raise ValueError(f"Unknown source or state for {identifier}.")
        seen.add(identifier)
        coverage.add(source)
        for field in ("title", "application", "observed", "next_gate", "reuse"):
            if not isinstance(case.get(field), str) or not case[field].strip():
                raise ValueError(f"Missing {field} for {identifier}.")
        if not case.get("assets"):
            raise ValueError(f"No source evidence for {identifier}.")
        for item in case["assets"]:
            parsed = urlsplit(item["url"])
            if item["format"] not in FORMATS or parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ValueError(f"Unknown format or nonpublic URL in {identifier}.")
            if item.get("sha256") and not re.fullmatch(r"[a-f0-9]{64}", item["sha256"]):
                raise ValueError(f"Invalid source SHA-256 for {identifier}.")
        if case["state"] in {"observed_dc", "observed_measurement"} and not case.get("repo_evidence"):
            raise ValueError(f"Bench evidence is required for {identifier}.")
        for ref in case.get("repo_evidence", []):
            path = (root / ref).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f"Missing repository evidence for {identifier}: {ref}.")
        validate_packed_evidence(case.get("repo_evidence", []), root, identifier)
    if coverage != set(source_ids):
        raise ValueError(f"Uncovered registered sources: {sorted(set(source_ids)-coverage)}.")
    return catalog["cases"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exploratory", action="store_true",
                        help="Query the scout queue instead of the registered-source case bank.")
    parser.add_argument("--source", help="Filter by exact source ID from the selected bank.")
    parser.add_argument("--format", choices=sorted(FORMATS))
    parser.add_argument("--state", choices=sorted(STATES))
    parser.add_argument("--json", action="store_true", help="Print full records instead of one-line summaries.")
    args = parser.parse_args()
    registry = json.loads((ROOT / "database/schematic-sources.json").read_bytes())
    registered = {source["id"] for source in registry["sources"]}
    if args.exploratory:
        catalog = json.loads((ROOT / "database/exploratory-schematic-cases.json").read_bytes())
        source_ids = {source["id"] for source in catalog["sources"]}
        if source_ids & registered:
            raise ValueError("Exploratory sources must not overwrite registered sources.")
    else:
        catalog = json.loads((ROOT / "database/schematic-test-cases.json").read_bytes())
        source_ids = registered
    if args.source and args.source not in source_ids:
        parser.error("Unknown source ID.")
    cases = validate(catalog, source_ids)
    selected = [case for case in cases if
                (not args.source or case["source_id"] == args.source)
                and (not args.state or case["state"] == args.state)
                and (not args.format or any(asset["format"] == args.format for asset in case["assets"]))]
    if args.json:
        print(json.dumps(selected, ensure_ascii=False, indent=2))
    else:
        for case in selected:
            print(f"{case['id']:<30} {case['state']:<17} {case['application']}")
        totals = Counter(case["state"] for case in selected)
        lane = "exploratory" if args.exploratory else "registered"
        print(f"{len(selected)} selected / {len(cases)} cataloged cases across {len(source_ids)} {lane} sources")
        print(", ".join(f"{name}: {n}" for name, n in sorted(totals.items())))


if __name__ == "__main__":
    main()

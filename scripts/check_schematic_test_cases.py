"""Validate and query the curated schematic test inventory without network access."""
import argparse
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

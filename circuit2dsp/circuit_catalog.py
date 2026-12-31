"""Read local circuit records for the Studio example list."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from circuit2dsp.source_completeness import record_completeness

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "database/circuits"
VALIDATION_GATES = ("pin_audit", "simulation", "studio", "automatic_topology", "paired_physical_audio")


def load_record(circuit_id):
    return json.loads((RECORDS / circuit_id / "record.json").read_text())


def _gate_has_evidence(record, gate):
    result = record.get("validation", {}).get(gate, {})
    evidence = result.get("evidence")
    if result.get("status") != "passed" or not isinstance(evidence, str) or not evidence:
        return False
    path = (ROOT / evidence.split("#", 1)[0]).resolve()
    return path.is_relative_to(ROOT) and path.is_file()


def studio_records():
    records = (load_record(path.parent.name) for path in sorted(RECORDS.glob("*/record.json")))
    items = []
    for record in records:
        if "studio" not in record or not record["example"]["listed"]:
            continue
        status = record["example"]["status"]
        completeness = record_completeness(record, ROOT)
        if status != "reference" and not (
            status == "validated" and completeness == "source_graph_verified"
            and all(_gate_has_evidence(record, gate) for gate in VALIDATION_GATES)
        ):
            continue
        asset = record.get("source_asset") or record.get("documentation", {}).get("url", "")
        url = urlsplit(asset)
        if url.scheme or url.netloc:
            if url.scheme != "https" or not url.hostname or url.username or url.password:
                raise ValueError(f"{record['id']} needs a public HTTPS source file.")
        else:
            path = (ROOT / asset).resolve()
            if not any(path.is_relative_to(ROOT / folder) for folder in ("examples", "fixtures")) or not path.is_file():
                raise ValueError(f"{record['id']} needs a source file in examples/ or fixtures/.")
            if path.suffix == ".cir" and record["studio"].get("netlist") != path.read_text().strip():
                raise ValueError(f"{record['id']} has a studio netlist that differs from {asset}.")
        items.append({
            "id": record["id"], "name": record["name"], "status": record["example"]["status"],
            "type": record["type"], "designer": record["designer"], "source_asset": asset,
            **record["studio"],
            "source_completeness": completeness,
            **({"complete_source_kind": {"owned-ideal-kicad-v1": "authored-ideal", "owned-ideal-text-v1": "authored-text"}.get(record["source_completeness"]["profile"], "external-native")}
               if completeness == "source_graph_verified" else {}),
        })
    return items


def listed_examples():
    """Keep the module endpoint compatible with existing clients."""
    for entry in studio_records():
        if entry["mode"] == "module":
            record = load_record(entry["id"])
            yield {**entry, "category": entry["type"], "site": record["site"], "readme": record["readme"]}

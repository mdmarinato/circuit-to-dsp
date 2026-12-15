"""Read local circuit records for the Studio example list."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "database/circuits"
VALIDATION_GATES = ("pin_audit", "simulation", "studio", "automatic_topology", "paired_physical_audio")


def load_record(circuit_id):
    return json.loads((RECORDS / circuit_id / "record.json").read_text())


def studio_records():
    records = (load_record(path.parent.name) for path in sorted(RECORDS.glob("*/record.json")))
    return [
        {
            "id": record["id"], "name": record["name"], "status": record["example"]["status"],
            "type": record["type"], "designer": record["designer"], **record["studio"],
        }
        for record in records
        if "studio" in record and record["example"]["listed"] and (
            record["example"]["status"] == "reference"
            or record["example"]["status"] == "validated"
            and all(record["validation"].get(gate, {}).get("status") == "passed"
                    for gate in VALIDATION_GATES)
        )
    ]


def listed_examples():
    """Keep the module endpoint compatible with existing clients."""
    for entry in studio_records():
        if entry["mode"] == "module":
            record = load_record(entry["id"])
            yield {**entry, "category": entry["type"], "site": record["site"], "readme": record["readme"]}

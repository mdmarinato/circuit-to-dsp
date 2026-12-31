"""Replay actual repository-authored native sources and their independent netlists."""
import json
from pathlib import Path
from hashlib import sha256
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.circuit_catalog import load_record
from circuit2dsp.circuit_graph import parse_netlist
from circuit2dsp.owned_source_contracts import OWNED, verify_owned_xml
from circuit2vult.kicad import export_xml
from circuit2vult.automatic import compare_graphs, convert


def run():
    rows = []
    with TemporaryDirectory() as tmp:
        for id, (stem, digest, values, partitions) in OWNED.items():
            record = load_record(id)
            source = ROOT / record["source_asset"]
            native = source.read_bytes()
            if sha256(native).hexdigest() != digest:
                raise ValueError(f"{id} does not match the pinned native bytes.")
            xml = export_xml(native)
            graph = verify_owned_xml(id, xml)
            comparison = compare_graphs(graph, parse_netlist(record["studio"]["netlist"]))
            out = Path(tmp) / id
            report = convert(source, out, reference=ROOT / record["source_revision"]["independent_netlist"])
            if (report["status"] != "passed" or report["reference"]["status"] != "matched"
                    or report["input_sha256"] != digest or report["hardware"] != "not_run"):
                raise ValueError(f"{id} native conversion or reference did not pass.")
            measurement = report["measurement"]
            errors = measurement.get("errors")
            if errors is None:
                errors = {key: measurement[key] for key in ("max_dc_error_v", "max_audio_error_v", "limit_v")}
            rows.append({"id": id, "native_sha256": digest, "components": len(values),
                         "contacts": sum(len(group) for group in partitions.values()),
                         "nets": len(partitions), "node_mapping": comparison,
                         "analysis": report["analysis"], "status": report["status"],
                         "measurement": errors})
    return {"scope": "complete authored ideal source graphs, digital only; no physical device claim",
            "rows": rows}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))

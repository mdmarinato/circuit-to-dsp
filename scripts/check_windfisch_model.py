"""Fail closed on exact model qualification for the pinned Windfisch bench."""
import argparse
import json
from pathlib import Path
import sys

from check_windfisch_cv import REVISION, characterize

BASE = f"https://github.com/Windfisch/analog-synth/blob/{REVISION}/"
SCHEMATIC = "simulation/vco/vco.sch"
PARTS = {"bcm847": "BCM847 matched dual", "hand_matched_bc547b": "hand-matched BC547B pair"}


def qualify(source):
    measurement = characterize(source)
    return {
        "status": "blocked",
        "same_hardware_verified": False,
        "simulation_executed": False,
        "source_revision": REVISION,
        "candidate": {
            "kind": "KiCad development simulation, not an as-built measurement netlist",
            "schematic": BASE + SCHEMATIC,
            "schematic_sha256": "e36579e0502207bb8e30d27f99618f010b273afbd31f27341a8a2e18cecd8f7c",
            "expo_pair": "two instances of BC546B (Q3/Q4)",
        },
        "blockers": [
            {
                "id": "transistor_model_mismatch",
                "evidence": BASE + SCHEMATIC + "#L735-L765",
                "required": "Verified per-variant device/pin/model mapping; no BC546B substitution",
            },
            {
                "id": "as_built_revision_and_populations_unbound",
                "evidence": BASE + "hardware/vco_mk1/README.md#differences-from-the-schematic-rev01",
                "required": "Acquisition-to-board mapping, populated values, jumpers, and trim settings",
            },
            {
                "id": "capture_conditions_unbound",
                "evidence": BASE + "measure_vco/experiments/20190625_1v_per_oct_response/README.md",
                "required": "Variant-specific calibration, supply and temperature conditions, and output tap/load",
            },
            {
                "id": "vendor_models_separately_licensed",
                "evidence": BASE + "README.md#licensing",
                "required": "Explicit provenance and compatible usage terms for all replacement device models",
            },
        ],
        "acquisition_firmware": measurement["acquisition_firmware"],
        "measurement_only": {
            key: {"measured_pair": PARTS[key], **record} for key, record in measurement["runs"].items()
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local directory of the existing pinned measurement files")
    args = parser.parse_args(argv)
    try:
        report = qualify(args.source)
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "invalid_measurement_input", "reason": str(error)}))
        return 1
    print(json.dumps(report, indent=2))
    # Even verified physical measurements are not proof of a matched model.
    return 2


if __name__ == "__main__":
    sys.exit(main())

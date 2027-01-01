"""Source-visible BMC114 roles, not native connectivity or fitted identities."""
import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ROLES={
    "break_control": {"200k":1,"100k":4},
    "threshold_ladders":{"100k":6},
    "band_isolation":{"10k":5},
    "band_wiper_feed":{"10k":5},
    "differential_mixer":{"100k":2},
    "final_amplifier":{"100k":1,"120k":1,"1k":1},
    "supply_filter":{"10":2},
}
BANDS=[{"label":2,"lower":"positive_2of3","upper":"positive_full","buffer_pins":[12,13,14]},
       {"label":1,"lower":"positive_1of3","upper":"positive_2of3","buffer_pins":[10,9,8]},
       {"label":0,"lower":"negative_1of3","upper":"positive_1of3","buffer_pins":[10,9,8]},
       {"label":-1,"lower":"negative_2of3","upper":"negative_1of3","buffer_pins":[5,6,7]},
       {"label":-2,"lower":"negative_full","upper":"negative_2of3","buffer_pins":[3,2,1]}]
def measure():
    raw=(ROOT/"database/source-revision-audits/bmc114-intake-1045.json").read_bytes()
    data=json.loads(raw)
    if data["source_sha256"]["documentation.pdf"]!="db23d4e4febaada610380aca18397775eb202f6effc76242a692f990c0c0e0b2":raise ValueError("Source identity differs")
    counts=Counter()
    for v in ROLES.values():counts.update(v)
    bom={"10":2,"1k":1,"10k":10,"100k":13,"120k":1,"200k":1}
    if counts!=Counter(bom):raise ValueError("Resistor count mismatch")
    return {"scope":"BMC114_page3_visible_roles_and_page4_BOM_multiplicity",
            "source_intake_sha256":sha256(raw).hexdigest(),"resistor_roles":ROLES,
            "drawn_resistor_counts":dict(counts),"bom_resistor_counts":bom,
            "drawn_pot_tracks":{"A100k":1,"B100k":7},
            "drawn_capacitors":{"10nF":6,"100nF":4,"10uF":2},
            "bands":BANDS,"clip_diode_count":10,"opamp_sections":10,
            "common_pin1_bus":"differential_minus","common_pin3_bus":"differential_plus",
            "band_feed_ohm":10000,"band_track_ohm":100000,
            "break_control_variant_15v_ohm":270000,"package_section_assignment_qualified":False,
            "native_netlist_physical_contacts_and_fitted_parts_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))

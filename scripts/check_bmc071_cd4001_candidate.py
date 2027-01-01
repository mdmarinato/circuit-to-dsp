"""Pinned TI CD4001B candidate pin, threshold and load-condition boundaries."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHA="efd87c8547128c4a4f88dc363a56e60da71533f9844c66d553b10cbfa3f1b475"
# Manually reconciled from pinned scanned functional diagram p1 and schematic p3.
GATES=((1,2,3),(5,6,4),(8,9,10),(12,13,11))
TABLE=[
 {"vdd_v":5.,"VIL_max_v":1.5,"VIH_min_v":3.5,"output_high_test_v":4.6,"source_current_min_25c_a":.00051,"source_current_min_full_temp_a":.00036,"propagation_typ_ns":125,"propagation_max_ns":250},
 {"vdd_v":10.,"VIL_max_v":3.,"VIH_min_v":7.,"output_high_test_v":9.5,"source_current_min_25c_a":.0013,"source_current_min_full_temp_a":.0009,"propagation_typ_ns":60,"propagation_max_ns":120},
 {"vdd_v":15.,"VIL_max_v":4.,"VIH_min_v":11.,"output_high_test_v":13.5,"source_current_min_25c_a":.0034,"source_current_min_full_temp_a":.0024,"propagation_typ_ns":45,"propagation_max_ns":90}]
def measure(pdf):
    if not pdf.is_file()or pdf.is_symlink()or sha256(pdf.read_bytes()).hexdigest()!=SHA:raise ValueError("Candidate data sheet differs")
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True).split())
    if "SCHS015C – Revised August 2003"not in s or "CD4001BE Active Production PDIP (N) | 14"not in s:
        raise ValueError("Candidate identity/package differs")
    source=json.loads((ROOT/"database/source-revision-audits/bmc071-visible-roles-1130.json").read_text())
    mapped=[{"input_pins":[a,b],"output_pin":c,"source_inputs":[source["NOR_visible_pin_roles"][str(a)],source["NOR_visible_pin_roles"][str(b)]],
             "source_output":source["NOR_visible_pin_roles"][str(c)]}for a,b,c in GATES]
    return {"scope":"BMC071_visible_NOR_roles_against_exact_TI_CD4001B_candidate",
            "candidate_pdf_sha256":SHA,"candidate_revision":"SCHS015C August 2003","candidate_orderable":"CD4001BE",
            "source_drawing_label":"4001N","candidate_gate_roles":mapped,"candidate_power_pins":{"7":"VSS","14":"VDD"},
            "candidate_recommended_vdd_v":[3.,18.],"candidate_abs_input_range_relative_vss_and_vdd":[-.5,.5],
            "candidate_abs_input_current_a":.01,"tabulated_conditions":TABLE,
            "dynamic_table_conditions":{"ambient_c":25,"input_rise_fall_ns":20,"load_capacitance_pf":50,"load_resistance_ohm":200000},
            "12v_direct_guaranteed_threshold_and_source_current_table_row_present":False,
            "actual_fitted_4001_variant_powerup_delay_release_order_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pdf",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().pdf),sort_keys=True,separators=(",",":"),allow_nan=False))

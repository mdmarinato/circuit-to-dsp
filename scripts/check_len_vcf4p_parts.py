"""Pinned primary SSI2140 document, source pin and nominal component boundaries."""
import argparse,json,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf4p_topology import SSI,measure as topology
DOC_SHA="6b31eac43aed8cb5997e8ec5f73e04b5bc7fae6c7430db285f40a80d3082ad11"
DOC_URL="https://soundsemiconductor.com/downloads/ssi2140datasheet.pdf"
ROLES={1:"cell_2_output",2:"cell_2_capacitor",3:"cell_2_input",4:"cell_1_output",5:"cell_1_capacitor",6:"cell_1_input",
       7:"exponential_control",8:"temperature_compensation",9:"Q_VCA_current_output",10:"ground",11:"negative_supply",
       12:"Q_VCA_current_control",13:"Q_VCA_noninverting_input",14:"cell_4_output",15:"cell_4_capacitor",
       16:"cell_4_input",17:"cell_3_output",18:"cell_3_capacitor",19:"cell_3_input",20:"positive_supply"}


def measure(directory):
    p=Path(directory)/"SSI2140-datasheet.pdf";raw=p.read_bytes()
    if p.is_symlink() or sha256(raw).hexdigest()!=DOC_SHA or not raw.startswith(b"%PDF"):raise ValueError("Exact manufacturer datasheet differs.")
    t=topology(directory);idx={v["ref"]:v for v in t["ledger"]}
    if idx["U1"]["contacts"]!={str(k):v for k,v in SSI.items()} or idx["R31"]["value"]!="33K" or idx["RV10"]["value"]!="10K" or idx["R22"]["value"]!="20K":
        raise ValueError("Exact original calibration network differs.")
    return {"scope":"original_SSI2140_primary_manufacturer_boundary_only","datasheet_url":DOC_URL,"datasheet_sha256":DOC_SHA,
            "revision":"3.1.1 March 2023","pin_roles":[{"pin":k,"role":v,"source_net":SSI[k]}for k,v in ROLES.items()],
            "source_pins_7_and_8_same_net":True,"source_pins_9_and_19_same_net":True,
            "manufacturer_nominal_gm_at_zero_expo_S":215e-6,"manufacturer_nominal_gm_range_at_zero_expo_S":[160e-6,270e-6],
            "manufacturer_frequency_scale_table_V_per_oct":-.0184,"manufacturer_application_formula_V_per_oct":-.018,
            "manufacturer_expo_input_range_V":[-.1,.3],"manufacturer_tempco_resistor_25C_ohm_range":[830,890,950],
            "manufacturer_powered_typ_tempco_ohm_approx":1000,"manufacturer_example_series_ohm":54900,
            "source_nominal_series_range_ohm":[33000,43000],
            "conditional_ideal_25C_divider_V_per_1V_range":[890/(43000+890),890/(33000+890)],
            "conditional_ideal_powered_1k_divider_V_per_1V_range":[1000/44000,1000/34000],
            "author_R31_scaling_variation_unresolved":True,"actual_cutoff_tracking_measured":False,
            "manufacturer_q_current_range_A":[0,500e-6],"manufacturer_typ_oscillation_current_A":222e-6,
            "source_q_current_series_ohm":20000,"conditional_ideal_q_driver_V_at_typ_oscillation":222e-6*20000,
            "manufacturer_recommended_cell_input_ohm":10000,"manufacturer_recommended_cell_ground_ohm":200,
            "source_timing_capacitor_F":1e-9,"manufacturer_minimum_capacitance_F":50e-12,
            "actual_SSI2140_model_obtained":False,"actual_resonance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))

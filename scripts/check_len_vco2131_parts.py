"""Bound primary SSI2131 pin table and nominal application equations.

This is documentation-derived instruction, not a proprietary chip model.
Do not infer absent TIME REVERSE/sine outputs from stray prose.
"""
import argparse,json,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vco2131_topology import SSI,measure as topology
DOC_SHA="996c9c19edbc3bc915914c5f3c4aa8ed01ad415c9e05455996c6f6cfa1e8c77b"
DOC_URL="https://soundsemiconductor.com/downloads/ssi2131datasheet.pdf"
ROLES={1:"saw_output",2:"pulse_output",3:"PWM_control",4:"triangle_output",5:"HF_tracking_current_output",
       6:"exponential_frequency_current_input",7:"negative_supply",8:"timing_capacitor",9:"ground",
       10:"hard_sync",11:"soft_sync",12:"linear_frequency_current_input",13:"exponential_scale_current_input",
       14:"reference_input",15:"bandwidth_compensation",16:"positive_supply"}


def measure(directory):
    p=Path(directory)/"SSI2131-datasheet.pdf";raw=p.read_bytes()
    if p.is_symlink() or sha256(raw).hexdigest()!=DOC_SHA or not raw.startswith(b"%PDF"):raise ValueError("Exact primary manufacturer datasheet differs.")
    t=topology(directory);idx={v["ref"]:v for v in t["ledger"]}
    if idx["U4"]["contacts"]!={str(k):v for k,v in SSI.items()} or idx["R17"]["value"]!="100K" or idx["R27"]["value"]!="47K" or idx["RV9"]["value"]!="5K" or idx["R28"]["value"]!="499K" or idx["C14"]["value"]!="3N9":
        raise ValueError("Original SSI2131 application component differs.")
    if idx["R29"]["value"]!="270R" or idx["R29"]["manufacturer_part"]!="MFR-12FTF52-470R" or idx["C13"]["value"]!="10N":
        raise ValueError("Original bandwidth compensation conflict differs.")
    return {"scope":"original_SSI2131_primary_pin_and_application_document_boundary_only",
            "manufacturer_datasheet_url":DOC_URL,"manufacturer_datasheet_sha256":DOC_SHA,"revision":"2.0 January 2021",
            "pin_roles":[{"pin":k,"role":v,"source_net":SSI[k]} for k,v in ROLES.items()],
            "source_hard_sync_grounded":True,"source_soft_sync_capacitor_F":10e-9,
            "reference_voltage_spec_V":[2.49,2.5,2.51],"source_reference_nominal_V":2.5,
            "manufacturer_positive_supply_spec_V":[4.75,5,5.25],
            "manufacturer_recommended_timing_cap_F":3.9e-9,"source_timing_cap_F":3.9e-9,
            "manufacturer_bandwidth_compensation":{"resistance_ohm":270,"capacitance_F":10e-9},
            "source_bandwidth_literal_ohm":270,"source_bandwidth_part_code_ohm":470,
            "source_bandwidth_installed_value_verified":False,
            "conditional_ideal_linear_current_A":2.5/499000,"conditional_ideal_pitch_current_A_per_V":1/100000,
            "manufacturer_approximate_scale_current_ratio":4.717,
            "manufacturer_approximate_scale_target_A_for_10uA_oct":47.17e-6,
            "conditional_ideal_source_scale_current_A_range":[2.5/52000,2.5/47000],
            "scale_range_approximation_is_measured_tracking":False,
            "manufacturer_triangle_frequency_formula":"Ic/(2*Vref*C)",
            "actual_internal_exponential_current_known":False,
            "pin_table_has_no_sine_or_time_reverse_pin":True,
            "stray_prose_not_used_as_pin_evidence":True,"actual_SSI2131_model_obtained":False,
            "installed_parts_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))

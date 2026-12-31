"""Pinned manufacturer facts for original SSI2164; no chip model substitution."""
import argparse,json,sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vca4_topology import SSI,measure as topology
DOC_SHA="85b8cc337c0e5dec022bcb64bbd64af2cc461fad3fdb2466ffc209c1d580af2c"
DOC_URL="https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf"
ROLES={1:"mode",2:"input_current_1",3:"control_voltage_1",4:"output_current_1",5:"output_current_2",6:"control_voltage_2",7:"input_current_2",8:"ground",
       9:"negative_supply",10:"input_current_3",11:"control_voltage_3",12:"output_current_3",13:"output_current_4",14:"control_voltage_4",15:"input_current_4",16:"positive_supply"}

def measure(directory):
    p=Path(directory)/"ssi2164datasheet.pdf"
    raw=p.read_bytes()
    if p.is_symlink() or sha256(raw).hexdigest()!=DOC_SHA or not raw.startswith(b"%PDF"):raise ValueError("Exact original manufacturer document differs.")
    t=topology(directory);idx={v["ref"]:v for v in t["ledger"]}
    if idx["U2"]["contacts"]!={str(k):v for k,v in SSI.items()} or idx["R4"]["value"]!="12K":
        raise ValueError("Literal source part differs.")
    return {"scope":"original_SSI2164_manufacturer_document_boundaries_only","datasheet_url":DOC_URL,"datasheet_sha256":DOC_SHA,
            "datasheet_revision":"3.4 February 2023","pin_roles":[{"pin":k,"manufacturer_role":v,"source_net":SSI[k]} for k,v in ROLES.items()],
            "manufacturer_nominal_gain_scale_v_per_db":-.033,"manufacturer_gain_range_db":[-100,20],
            "manufacturer_current_input_handling_peak_A":.001,"manufacturer_output_compliance_abs_v":.1,
            "manufacturer_application_input_series_RC":{"resistance_ohm":220,"capacitance_f":1.2e-9},
            "source_mode_resistor_ohm":12000,"source_positive_rail_v":12.,"manufacturer_example_mode_pin_bias_v_approx":.65,
            "conditional_ideal_mode_current_A":(12-.65)/12000,"mode_current_measured":False,
            "actual_SSI2164_spice_model_obtained":False,"installed_parts_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))

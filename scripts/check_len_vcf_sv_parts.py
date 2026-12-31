"""Exact primary-authored component documents, not installed-part/model proof.

The original Curtis datasheet linked by the author is a scanned 2-page
document, visually reviewed (no embedded text). Akaneohm family document
is also manufacturer-authored, obtained from a distributor mirror.
"""
import argparse,json
from hashlib import sha256
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_vcf_sv_topology import measure as topology,CEM

DOCS={
 "CEM3320-VCF.pdf":("568dafbbd01c7ba29c56a234ebc1bc58093a0322f51d60fe30030337e0904ad1","https://electricdruid.net/wp-content/uploads/2017/06/CEM3320-VCF.pdf"),
 "Akaneohm_Tempco.pdf":("7facdaaba4ba23e8199bddf8fdff145f4ec681caaaf2fb19f12b596d803ca15d","https://www.thonk.co.uk/wp-content/uploads/2020/03/Akaneohm_Tempco.pdf"),
}
# Manually reviewed manufacturer block diagram, page 1: only pin roles,
# no reconstructed internal arrangement or substitute circuit model.
MANUFACTURER_ROLES={1:"input_A",2:"input_B",3:"ground",4:"capacitor_B",5:"capacitor_A",
                    6:"output_B",7:"output_A",8:"resonance_signal",9:"resonance_control",
                    10:"output_D",11:"capacitor_D",12:"frequency_control",13:"negative_supply",
                    14:"positive_supply",15:"output_C",16:"capacitor_C",17:"input_C",18:"input_D"}

def measure(directory):
    t=topology(directory);p=Path(directory);idx={v["ref"]:v for v in t["ledger"]}
    for name,(digest,url) in DOCS.items():
        data=(p/name).read_bytes()
        if sha256(data).hexdigest()!=digest or not data.startswith(b"%PDF"):raise ValueError("Exact source document differs: "+name)
    if idx["U1"]["contacts"]!={str(k):v for k,v in CEM.items()} or idx["RT1"]["manufacturer_part"]!="LT16S102F33":
        raise ValueError("Original chip or RT1 source differs.")
    rows=[{"pin":k,"manufacturer_role":role,"source_net":CEM[k],"explicitly_unconnected":CEM[k].startswith("unconnected-")}
          for k,role in MANUFACTURER_ROLES.items()]
    return {"scope":"exact_primary_authored_CEM3320_and_RT1_family_document_boundary",
            "documents":{n:{"sha256":v[0],"url":v[1]} for n,v in DOCS.items()},
            "manufacturer_diagram_pin_roles":rows,"CEM_typical_test_conditions":{"positive_supply_v":15,"feedback_resistance_ohm":100000,"ambient_c":25},
            "CEM_pole_frequency_control_scale_mV_per_decade":[57.5,60,62.5],
            "CEM_pole_frequency_scale_TCR_ppm_per_C":[3000,3300,3600],
            "CEM_negative_supply_current_limiting_resistor_required":True,
            "RT1_source_part":"LT16S102F33","RT1_family_nominal_ohm":1000,"RT1_family_TCR_ppm_per_C":3300,
            "RT1_family_TCR_relative_tolerance":.1,"RT1_exact_F_tolerance_suffix_verified":False,
            "RT1_thermal_contact_required_by_module_author":True,"actual_thermal_coupling_verified":False,
            "exact_CEM3320_spice_model_obtained":False,"physical_fidelity":"not_run","whole_circuit_DSP_qualified":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),sort_keys=True,separators=(",",":"),allow_nan=False))

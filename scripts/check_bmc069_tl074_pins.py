"""Exact TI candidate pin table and recommended-condition boundary."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHA="e884f5ddb351d5652c811182d05e696dc57f101c3c7a40b63f23d072e3b9136a"
PINS={1:"1OUT",2:"1IN–",3:"1IN+",4:"VCC+",5:"2IN+",6:"2IN–",7:"2OUT",8:"3OUT",9:"3IN–",10:"3IN+",11:"VCC–",12:"4IN+",13:"4IN–",14:"4OUT"}
def measure(pdf):
    if not pdf.is_file()or pdf.is_symlink()or sha256(pdf.read_bytes()).hexdigest()!=SHA:raise ValueError("Candidate sheet differs")
    s=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True)
    start=s.index("Table 4-6. Pin Functions: TL074x");table=s[start:s.index("Submit Document Feedback",start)]
    for pin,role in PINS.items():
        actual=next(line.split()for line in table.splitlines()if line.split()and line.split()[0]==role)
        if int(actual[1])!=pin:raise ValueError("Candidate pin role differs")
    flat=" ".join(s.split())
    for phrase in ("TL074CN Active Production PDIP (N) | 14","TL074IN Active Production PDIP (N) | 14",
                   "All other devices 4.5 40","All other devices (VCC–) + 4 (VCC+) + 0.1",
                   "VO = 0 V, no load 1.4 2.5 mA"):
        if phrase not in flat:raise ValueError("Candidate condition differs: "+phrase)
    r=json.loads((ROOT/"database/source-revision-audits/bmc069-visible-roles-1110.json").read_text())
    return {"scope":"BMC069_visible_quad_pin_roles_against_TI_TL074_PDIP_candidates",
            "candidate_pdf_sha256":SHA,"candidate_pin_roles":PINS,"original_visible_pin_roles":r["quad_visible_pin_roles"],
            "candidate_orderables":["TL074CN","TL074IN"],"original_bom_package_note":"8 Pin DIP","original_socket_note":"14 pin DIP",
            "candidate_recommended_supply_span_v":[4.5,40],"source_nominal_supply_span_v":24.,
            "candidate_recommended_input_at_forced_plus_minus_12v":[-8.,12.1],
            "candidate_15v_no_load_typ_per_amp_a":.0014,
            "conditional_four_amp_10ohm_rail_drop_v":4*.0014*10,
            "actual_installed_variant_and_open_loop_recovery_shared_package_supply_and_native_contacts_qualified":False,
            "whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pdf",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().pdf),sort_keys=True,separators=(",",":"),allow_nan=False))

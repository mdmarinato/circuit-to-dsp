"""Current manufacturer candidate pin table and revision-conditioned bandwidth."""
import argparse
import json
import re
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SHA="f01c5b77693f2dfa67518adcb7d7afda77d37199571b54db089c031511fad3f6"
PINS={1:"1OUT",2:"1IN–",3:"1IN+",4:"VCC+",5:"2IN+",6:"2IN–",7:"2OUT",8:"3OUT",9:"3IN–",10:"3IN+",11:"VCC–",12:"4IN+",13:"4IN–",14:"4OUT"}
def measure(pdf):
    if pdf.is_symlink()or not pdf.is_file()or sha256(pdf.read_bytes()).hexdigest()!=SHA:raise ValueError("Candidate PDF differs")
    text=" ".join(subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True).split())
    start=text.index("Table 4-5. Pin Functions: TL084x");end=text.index("(1) I =",start)
    table=text[start:end]
    for num,name in PINS.items():
        if not re.search(re.escape(name)+r" "+str(num)+r" (?:I|O|—) ",table):raise ValueError("Pin role differs")
    for phrase in ("SLOS081O","TL084CN Active Production PDIP (N) | 14","TL084IN Active Production PDIP (N) | 14",
                   "All NS and PS packages; All TL08xM devices 3 GBW MHz product All other devices 5.25",
                   "from 3 MHz to 5.25 MHz","VO = 0 V; no load 1.4 2.5 mA"):
        if phrase not in text:raise ValueError("Candidate condition differs: "+phrase)
    src=json.loads((ROOT/"database/source-revision-audits/bmc115-visible-roles-1064.json").read_text())
    if set(src["quad_opamp_visible_pins"])!={str(k)for k in PINS}:raise ValueError("Visible pin count differs")
    return {"scope":"BMC115_TL084_current_TI_candidate_and_revision_boundary","candidate_sha256":SHA,"revision":"SLOS081O",
        "board_label":"TL084P","bom_family":"TL084","candidate_PDIP_N_orderables":["TL084CN","TL084IN"],"candidate_pin_roles":PINS,
        "source_visible_node_roles":src["quad_opamp_visible_pins"],
        "documented_TYP_GBW_MHz_current_PDIP_candidate":5.25,"documented_TYP_GBW_MHz_other_package_M":3,
        "document_revision_history_prior_non_NS_PS_M_GBW_MHz":3,
        "candidate_typical_no_load_a_per_amplifier_at_15v_25c":.0014,
        "conditional_noise_gain_101_nominal_one_pole_bandwidth_hz":{"3MHz":3e6/101,"5p25MHz":5.25e6/101},
        "actual_installed_manufacturer_suffix_bandwidth_and_12v_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--pdf",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().pdf),sort_keys=True,separators=(",",":"),allow_nan=False))

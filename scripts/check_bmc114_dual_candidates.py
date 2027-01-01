"""Separate manufacturer candidate pin/current evidence for conflicting dual labels."""
import argparse
import json
import re
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCES={"tl062.pdf":"e4381396a0e62f1677d1f4c8e9b5d61f941dbe31484fa8c31e4bec637e131770",
         "tl072.pdf":"e884f5ddb351d5652c811182d05e696dc57f101c3c7a40b63f23d072e3b9136a"}
PINS={1:"1OUT",2:"1IN–",3:"1IN+",4:"VCC–",5:"2IN+",6:"2IN–",7:"2OUT",8:"VCC+"}
def measure(directory):
    texts={}
    for name,digest in SOURCES.items():
        p=Path(directory)/name
        if not p.is_file()or p.is_symlink()or sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError("Candidate source differs")
        texts[name]=" ".join(subprocess.check_output(["pdftotext","-layout",str(p),"-"],text=True).split())
    a=texts["tl062.pdf"];b=texts["tl072.pdf"]
    for n,text,rev,parts in (("062",a,"SLOS078N",("TL062CP","TL062IP")),("072",b,"SLOS080W",("TL072CP","TL072IP"))):
        if rev not in text:raise ValueError("Missing revision")
        for part in parts:
            if not re.search(r"\b"+part+r" Active Production PDIP \(P\) \| 8\b",text):raise ValueError("Missing PDIP candidate")
    for pin,role in PINS.items():
        if not re.search(re.escape(role)+r" "+str(pin)+r" (?:Input|Output|—)",b):raise ValueError("TL072 pin differs")
    for pin,role in PINS.items():
        if role.startswith("VCC"):
            supply_row="VCC– 4 4 10 11 16" if pin==4 else "VCC+ 7 8 20 4 6"
            if supply_row not in a:raise ValueError("TL062 supply pin differs")
            continue
        if not re.search(re.escape(role)+r" — "+str(pin)+r" ",a):raise ValueError("TL062 pin differs")
    for phrase in ("VCC± = ±15 V, RL = 10 kΩ","VO = 0, No load, TA = 25°C 200 250"):
        if phrase not in a:raise ValueError("TL062 condition differs")
    for phrase in ("at VS = (VCC+) – (VCC–) = ±15 V and TA = 25°C","VO = 0 V, no load 1.4 2.5 mA"):
        if phrase not in b:raise ValueError("TL072 condition differs")
    source=json.loads((ROOT/"database/source-revision-audits/bmc114-board-roles-1055.json").read_text())
    if (source["board_visible_dual_label"],source["bom_dual_label"])!=("TL062P","TL072"):raise ValueError("Original source labels differ")
    return {"scope":"BMC114_separate_TI_dual_opamp_candidate_evidence_not_fitted_part",
      "candidate_sha256":SOURCES,"candidate_revisions":{"TL062":"SLOS078N","TL072":"SLOS080W"},
      "candidate_pdips":{"TL062":["TL062CP","TL062IP"],"TL072":["TL072CP","TL072IP"]},
      "candidate_same_numbered_roles":PINS,"artwork_label":"TL062P","bom_label":"TL072",
      "condition":{"forced_rails_v":15,"temperature_c":25,"output_v":0,"load":"no_load"},
      "candidate_typical_supply_current_a_per_amplifier":{"TL062":.0002,"TL072":.0014},
      "candidate_max_supply_current_a_per_amplifier":{"TL062":.00025,"TL072":.0025},
      "candidate_typical_two_amplifier_10ohm_drop_v":{"TL062":.004,"TL072":.028},
      "actual_installed_identity_native_pin_netlist_real_rail_drop_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

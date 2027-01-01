"""Pin-role correspondence with TI TL064 family candidate, not installed identity."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc106_visible_connectivity import measure as visible
SHA="e4381396a0e62f1677d1f4c8e9b5d61f941dbe31484fa8c31e4bec637e131770"
SOURCE="https://www.ti.com/lit/ds/symlink/tl064.pdf"
def measure(directory):
    directory=Path(directory);p=directory/"tl064.pdf"
    if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=SHA:raise ValueError("Manufacturer PDF missing or differs")
    page=subprocess.check_output(["pdftotext","-f","5","-l","5","-layout",str(p),"-"],text=True)
    expected={"1IN–":2,"1IN+":3,"1OUT":1,"2IN–":6,"2IN+":5,"2OUT":7,
              "3IN–":9,"3IN+":10,"3OUT":8,"4IN–":13,"4IN+":12,"4OUT":14,
              "VCC–":11,"VCC+":4}
    actual={}
    for line in page.splitlines():
        parts=line.split()
        if parts and parts[0] in expected:actual[parts[0]]=int(parts[4])
    if actual!=expected:raise ValueError("Manufacturer TL064 non-FK pin column differs")
    r=visible(directory);rows=[]
    for i in (1,2):
        for n,role in enumerate(("input","pole1","pole2","resonance"),1):
            section=r["opamp_sections"][f"{role}{i}"]
            for label in ("IN+","IN–","OUT"):
                pin=actual[f"{n}{label}"]
                rows.append({"channel_drawing":i,"role":role,"candidate_function":f"{n}{label}","pin":pin,
                    "drawn_net":section.get(str(pin)),"match":str(pin) in section})
        for label in ("VCC+","VCC–"):
            pin=actual[label];power=r["power_pin_roles"][i-1]
            rows.append({"channel_drawing":i,"role":"power","candidate_function":label,"pin":pin,
                "drawn_net":power.get(str(pin)),"match":power.get(str(pin))==("vp" if label=="VCC+" else "vn")})
    return {"scope":"BMC106_visible_TL064_14_pin_family_correspondence_not_installed_orderable",
        "manufacturer_url":SOURCE,"manufacturer_sha256":SHA,"manufacturer_document":"SLOS078N August 2023 table 5-1",
        "manufacturer_14_pin_roles":actual,"rows":rows,"matches":sum(q["match"]for q in rows),
        "BOM_allows_other_same_pinout_quad":True,"actual_manufacturer_grade_and_package_assignment_qualified":False,
        "actual_electrical_model_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

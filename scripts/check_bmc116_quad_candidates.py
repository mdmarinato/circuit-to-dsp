"""Original TL064P versus TL074 candidate roles and distinct current conditions."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HASHES={"tl062.pdf":"e4381396a0e62f1677d1f4c8e9b5d61f941dbe31484fa8c31e4bec637e131770",
        "tl072.pdf":"e884f5ddb351d5652c811182d05e696dc57f101c3c7a40b63f23d072e3b9136a"}
PINS={1:"1OUT",2:"1IN–",3:"1IN+",4:"VCC+",5:"2IN+",6:"2IN–",7:"2OUT",8:"3OUT",9:"3IN–",10:"3IN+",11:"VCC–",12:"4IN+",13:"4IN–",14:"4OUT"}
def measure(directory):
    text={}
    for n,h in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=h:raise ValueError("Candidate source differs")
        text[n]=subprocess.check_output(["pdftotext","-layout",str(p),"-"],text=True)
    a=text["tl062.pdf"];b=text["tl072.pdf"];start=b.index("Table 4-6. Pin Functions: TL074x");btable=b[start:b.index("Submit Document Feedback",start)]
    atable=a[a.index("Table 5-1. Pin Functions"):a.index("(1)     I = input",a.index("Table 5-1. Pin Functions"))]
    for pin,role in PINS.items():
        ar=next(line.split()for line in atable.splitlines()if line.split()and line.split()[0]==role)
        br=next(line.split()for line in btable.splitlines()if line.split()and line.split()[0]==role)
        if int(ar[4])!=pin or int(br[1])!=pin:raise ValueError("Candidate role differs")
    for t,parts in ((a,("TL064CN","TL064IN")),(b,("TL074CN","TL074IN"))):
        for part in parts:
            if part+" Active Production PDIP (N) | 14" not in " ".join(t.split()):raise ValueError("PDIP candidate differs")
    if "VO = 0, No load, TA = 25°C 200 250"not in " ".join(a.split())or "VO = 0 V, no load 1.4 2.5 mA"not in " ".join(b.split()):raise ValueError("Candidate current condition differs")
    src=json.loads((ROOT/"database/source-revision-audits/bmc116-board-roles-1089.json").read_text())
    if (src["board_visible_quad_label"],src["bom_quad_label"])!=("TL064P","TL074"):raise ValueError("Original labels differ")
    return {"scope":"BMC116_TL064_TL074_distinct_TI_quad_candidates",
        "candidate_pdf_sha256":HASHES,"candidate_pin_roles":PINS,"candidate_orderables":{"TL064":["TL064CN","TL064IN"],"TL074":["TL074CN","TL074IN"]},
        "source_artwork_label":"TL064P","source_bom_label":"TL074",
        "at_15v_no_load_25c_typical_current_a_per_amplifier":{"TL064":.0002,"TL074":.0014},
        "conditional_four_amplifier_10ohm_drop_v":{"TL064":.008,"TL074":.056},
        "actual_installed_quad_12v_comparator_output_recovery_and_bandwidth_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

"""Compare documented TL062/TL022 pin roles without selecting the fitted dual."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc107_visible_connectivity import measure as visible
SHAS={"tl06x.pdf":"e4381396a0e62f1677d1f4c8e9b5d61f941dbe31484fa8c31e4bec637e131770",
      "tl022.pdf":"2d3121976f7247bf8447ad864a0de5d69535ba05ff7866149ac398cd7bbefabb"}
def measure(directory):
    directory=Path(directory)
    for name,digest in SHAS.items():
        p=directory/name
        if p.is_symlink()or not p.is_file()or sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError("Manufacturer source differs")
    t=subprocess.check_output(["pdftotext","-f","5","-l","5","-layout",str(directory/"tl06x.pdf"),"-"],text=True)
    dual={};quad={}
    keys={"1IN–","1IN+","1OUT","2IN–","2IN+","2OUT","VCC–","VCC+"}
    for line in t.splitlines():
        q=line.split()
        if q and q[0] in keys:dual[q[0]]=int(q[2])
        if q and q[0] in keys|{"3IN–","3IN+","3OUT","4IN–","4IN+","4OUT"}:quad[q[0]]=int(q[4])
    p1=" ".join(subprocess.check_output(["pdftotext","-f","1","-l","1","-layout",str(directory/"tl022.pdf"),"-"],text=True).split())
    for phrase in ("TL022C . . . D OR P PACKAGE","1OUT 1 8 VCC","1IN – 2 7 2OUT","1IN + GND 3 6 2IN – 2IN +","4 5"):
        if phrase not in p1:raise ValueError("TL022 top-view pin evidence differs: "+phrase)
    # Read top-view diagram for 8-pin package; the lower 10-pin U layout is distinct.
    tl022={"1OUT":1,"1IN–":2,"1IN+":3,"VCC–":4,"2IN+":5,"2IN–":6,"2OUT":7,"VCC+":8}
    if dual!=tl022:raise ValueError("8-pin candidate mismatch")
    r=visible(directory);rows=[]
    for name,table,roles,power in (("TL062",dual,("comparator2","comparator1"),"dual"),
                                   ("TL022",tl022,("comparator2","comparator1"),"dual"),
                                   ("TL064",quad,("NONE","BOTH","1ONLY","2ONLY"),"quad")):
        for i,role in enumerate(roles,1):
            for fn in ("IN+","IN–","OUT"):
                pin=table[f"{i}{fn}"];net=r["opamp_sections"][role]["pins"].get(str(pin))
                rows.append({"candidate":name,"function":f"{i}{fn}","pin":pin,"drawn_role":role,"net":net,"match":net is not None})
        for fn in ("VCC+","VCC–"):
            pin=table[fn];net=r["power_pin_roles"][power].get(str(pin))
            rows.append({"candidate":name,"function":fn,"pin":pin,"drawn_role":power,"net":net,"match":net==("vp"if fn=="VCC+"else "vn")})
    return {"scope":"BMC107_manufacturer_candidate_pin_roles_not_fitted_device",
        "manufacturer_sha256":SHAS,"manufacturer_urls":["https://www.ti.com/lit/ds/symlink/tl062.pdf","https://www.ti.com/lit/ds/symlink/tl022.pdf"],
        "rows":rows,"matches":sum(q["match"]for q in rows),"TL022_8pin_label_pin4":"GND (negative supply in split-rail use)",
        "actual_dual_identity":None,"electrical_performance_interchangeable_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

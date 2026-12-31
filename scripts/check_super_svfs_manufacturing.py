"""Original SVFs rev3 BOM/placement and main Gerber outline, no copper claim."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_manufacturing import compare
from scripts.check_super_svfs_intake import pinned,HASHES
OUTLINE="svfs_2164_2021_v3.GKO"
KEYS=("jlcpcb/SVFs_2164_2021_REV3_JLCBOM.csv","jlcpcb/SVFs_2164_2021_REV3_JLCXY.csv","jlcpcb/SVFs_2164_2021_REV3_gerber.zip")

def measure(directory):
    f=pinned(directory);b,p,z=(f[k]for k in KEYS)
    r=compare(b,p,z,outline_name=OUTLINE);negative=[]
    for name,modified in (("renamed_placement",p.replace(b"C1,",b"X1,",1)),
                          ("duplicate_placement",p.rstrip(b"\r\n")+b"\r\n"+p.splitlines()[1]+b"\r\n")):
        try:compare(b,modified,z,outline_name=OUTLINE)
        except ValueError as e:negative.append({"control":name,"reason":str(e)})
        else:raise ValueError("Manufacturing control escaped: "+name)
    return {"scope":"original_SVFs_revision_3_manufacturing_identity_and_outline_bounds","source_sha256":{k:HASHES[k]for k in KEYS},
            "native_Gerber_outline_filename":OUTLINE,**r,"negative_controls":negative,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

"""Compare original separately named VCAs Rev1 placement and Rev2 manufacturing records."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_manufacturing import compare
from scripts.check_super_vcas_intake import pinned,HASHES
OUTLINE="VCAs_2022_REV2.GKO"
KEYS=("jlcpcb/VCAS_2022_REV2_JLCBOM.csv","jlcpcb/VCAS_2022_REV1_JLCXY.csv","jlcpcb/VCAs_2022_REV2_gerber.zip")

def measure(directory):
    f=pinned(directory);b,p,z=(f[k]for k in KEYS)
    r=compare(b,p,z,outline_name=OUTLINE);negative=[]
    first=p.splitlines()[1].split(b",",1)[0]
    for name,modified in (("renamed_placement",p.replace(first+b",",b"X999,",1)),
                          ("duplicate_placement",p.rstrip(b"\r\n")+b"\r\n"+p.splitlines()[1]+b"\r\n")):
        try:compare(b,modified,z,outline_name=OUTLINE)
        except ValueError as e:negative.append({"control":name,"reason":str(e)})
        else:raise ValueError("Manufacturing control escaped: "+name)
    return {"scope":"original_VCAs_manufacturing_identity_and_outline_across_explicit_revision_filenames",
            "source_sha256":{k:HASHES[k]for k in KEYS},"native_Gerber_outline_filename":OUTLINE,
            "placement_filename_revision":1,"BOM_and_Gerber_filename_revision":2,
            "same_actual_manufacturing_revision_qualified":False,**r,"negative_controls":negative,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

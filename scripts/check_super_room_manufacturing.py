"""Original ROOM Rev1 BOM/placement/outline correspondence, not electrical continuity."""
import argparse
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_room_intake import pinned,ASSETS
from scripts.check_super_scanner_manufacturing import compare
KEYS=("room_REV1_JLCBOM.csv","room_REV1_JLCXY.csv","room_REV1_gerber.zip")
OUTLINE="plate_REV1.GKO"
def measure(directory):
    f=pinned(directory);b,p,z=(f[k]for k in KEYS)
    r=compare(b,p,z,outline_name=OUTLINE)
    negative=[];first=p.splitlines()[1].split(b",",1)[0]
    for name,modified in (("renamed_placement",p.replace(first+b",",b"X999,",1)),
                          ("duplicate_placement",p.rstrip(b"\r\n")+b"\r\n"+p.splitlines()[1]+b"\r\n"),
                          ("outside_outline",p.replace(p.splitlines()[1],first+b",1000,1000,Bottom,180",1))):
        try:
            bad=compare(b,modified,z,outline_name=OUTLINE)
            if name!="outside_outline"or bad["outside_outline"]!=[first.decode()]:
                raise RuntimeError("Negative control escaped")
            negative.append({"control":name,"outside_outline":bad["outside_outline"]})
        except ValueError as e:
            if name=="outside_outline":raise
            negative.append({"control":name,"reason":str(e)})
    if r["outside_outline"]:raise ValueError("Original placement outside outline")
    return {"scope":"original_ROOM_Rev1_manufacturing_membership_and_outline","source_sha256":{k:ASSETS[k]["sha256"]for k in KEYS},
            "native_Gerber_outline_filename":OUTLINE,"outer_archive_ROOM_Rev1_internal_plate_Rev1_label_mismatch":True,**r,"negative_controls":negative,
            "same_actual_manufacturing_batch_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

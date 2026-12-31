"""Same-revision DRC diagnostics of the newly registered Len Popp sources.

Retain annotation/pad identity refusals separately from CAD DRC. Original
files are pinned and only temporary snapshots are passed to the CAD tool.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer1_intake import HASHES as MIXER,pinned as mixer_pinned
from scripts.check_len_attenuverter_intake import HASHES as ATTEN,pinned as atten_pinned
from scripts.check_native_board_drc import run


def measure(mixer,atten):
    mixer_pinned(mixer);atten_pinned(atten)
    out=[]
    for name,directory,hashes in (("Mixer1",mixer,MIXER),("Attenuverter",atten,ATTEN)):
        expected={n:v for n,v in hashes.items() if n.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))}
        try:
            result=run(directory,name,expected)
            out.append({"module":name,"status":"observed","result":result})
        except (ValueError,RuntimeError) as e:
            out.append({"module":name,"status":"refused","reason":str(e)})
    return {"scope":"same_revision_original_board_DRC_diagnostic_only","checks":out,
            "source_certified":False,"physical_fidelity":"not_run","whole_circuit_DSP_qualified":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mixer1",type=Path,required=True);p.add_argument("--attenuverter",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.mixer1,a.attenuverter),indent=2,allow_nan=False))

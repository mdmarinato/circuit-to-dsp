"""Same-revision original Audiout DRC under pinned temporary snapshot."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_intake import HASHES,pinned
from scripts.check_native_board_drc import run


def measure(directory):
    pinned(directory)
    result=run(directory,"Audiout",{n:v for n,v in HASHES.items() if n.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))})
    return {"scope":"same_revision_original_audiout_DRC_only","source_certified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run","result":result}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),indent=2,allow_nan=False))

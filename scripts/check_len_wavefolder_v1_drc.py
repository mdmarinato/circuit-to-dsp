"""Original same-revision Wavefolder DRC; no repair or waiver."""
import argparse,json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_wavefolder_v1_intake import HASHES,pinned,REVISION
from scripts.check_native_board_drc import run


def measure(directory):
    pinned(directory)
    expected={n:v for n,v in HASHES.items() if n.endswith((".kicad_sch",".kicad_pcb",".kicad_pro"))}
    result=run(directory,"Wavefolder",expected)
    return {"scope":"original_Wavefolder_v1_same_revision_DRC_diagnostic_only","source_revision":REVISION,
            "result":result,"source_certified":False,
            "original_board_comparison_refusal":"Anonymous electrical board pad.",
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))

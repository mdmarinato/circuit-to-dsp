"""Exact original LFO legacy metadata syntax review, not a parser waiver.

Only the 77 literal bare ki_fp_filters footprint metadata keys on this pinned
board are quoted in a separate in-memory diagnostic. No component reference,
value, pad, net, geometry or original file is altered. Preserve default
strict refusal and any next refusal, never infer copper continuity.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.native_hierarchy_source import _parse_native
from circuit2dsp.native_pcb_pair import _children,compare_schematic_pcb
from scripts.check_len_lfo_analog_intake import pinned,export_xml,HASHES
from scripts.check_len_mixer1_intake import anonymous_pads


def diagnostic_copy(board):
    if sha256(board).hexdigest()!=HASHES["LFO-Analog.kicad_pcb"]:
        raise ValueError("Not the exact pinned original LFO board.")
    root=_parse_native(board,"kicad_pcb")
    bare=Counter(t[1] for f in _children(root,"footprint") for t in _children(f,"property")
                 if len(t)>2 and isinstance(t[1],str) and not t[1].startswith('"'))
    if bare!={"ki_fp_filters":77}:raise ValueError("Exact legacy property population differs.")
    # The pinned token spelling is in footprint metadata with no electrical
    # role. Preserve every other byte, including line endings.
    adjusted,count=re.subn(rb'\(property ki_fp_filters ',b'(property "ki_fp_filters" ',board)
    if count!=77:raise ValueError("Exact legacy token count differs.")
    return adjusted,count


def measure(directory):
    files=pinned(directory);xml,_=export_xml(files);original=files["LFO-Analog.kicad_pcb"]
    try:compare_schematic_pcb(xml,original)
    except ValueError as e:strict={"status":"refused","reason":str(e)}
    else:raise ValueError("Expected original default refusal.")
    if strict["reason"]!="Expected a quoted sheet file property.":raise ValueError("Original refusal differs.")
    adjusted,count=diagnostic_copy(original)
    try:result={"status":"observed","result":compare_schematic_pcb(xml,adjusted)}
    except ValueError as e:result={"status":"refused","reason":str(e)}
    try:anonymous={"status":"observed","inventory":anonymous_pads(adjusted)}
    except ValueError as e:anonymous={"status":"refused","reason":str(e)}
    return {"scope":"exact_pinned_lfo_legacy_metadata_copy_diagnostic_only",
            "original_board_sha256":sha256(original).hexdigest(),"diagnostic_board_sha256":sha256(adjusted).hexdigest(),
            "metadata_keys_quoted":count,"metadata_key":"ki_fp_filters","strict_original":strict,
            "diagnostic_comparison":result,"diagnostic_anonymous_pads":anonymous,
            "default_gate_unchanged":True,"original_file_modified":False,"copper_continuity_verified":False,
            "source_certified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))

"""Original BMC097 source: explicit polarity prose conflict and review-only net boundary."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call

HASHES={"index.html":"b40816154c9e087f8782c66c0f634e6bc3ed2787e9eeb1a16eaf8a8fefa12e4c",
        "documentation.pdf":"1f290aec6a858c86660dbc48999f1124a27530b63a7eb168ef4f66c6e00f15c5"}


def pinned(directory):
    result={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink() or not p.is_file():raise ValueError("Missing exact author source")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=digest:raise ValueError("Original source differs")
        result[name]=raw
    return result


def measure(directory):
    f=pinned(directory)
    text=subprocess.check_output(["pdftotext","-layout",str(directory/"documentation.pdf"),"-"],text=True,timeout=30)
    flat=" ".join(text.split())
    for phrase in ("Last updated 2-14-2023","The upper converter outputs positive voltages from negative voltages",
                   "normalized to the positive/negative output jacks","100K 15",
                   "1N4148 8","PJ-323M"):
        if phrase not in flat:raise ValueError("Exact source evidence differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:result={route:call(server.server_address,route,f["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();worker.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:
        raise ValueError("Unqualified original accepted")
    return {"scope":"BMC097_original_visible_rectifier_recombiner_and_prose_conflict",
            "source_sha256":HASHES,"author_revision":"2023-02-14","schematic_page":3,"bom_page":4,
            "author_pdf":result,"visible_stage_roles":[
                {"stage":"input_inverting_sum","device":"TL074P","pins_inverting_noninverting_output":[2,3,1]},
                {"stage":"upper_NEGOUT","device":"TL074P","pins_inverting_noninverting_output":[6,5,7]},
                {"stage":"lower_POSOUT","device":"TL074P","pins_inverting_noninverting_output":[9,10,8]},
                {"stage":"POSRET_inverting_halfwave","device":"TL072P","pins_inverting_noninverting_output":[2,3,1]},
                {"stage":"NEGRET_inverting_halfwave","device":"TL074P","pins_inverting_noninverting_output":[13,12,14]},
                {"stage":"output_inverting_sum","device":"TL072P","pins_inverting_noninverting_output":[6,5,7]}],
            "visible_upper_label":"NEGOUT","visible_lower_label":"POSOUT",
            "prose_upper_output":"positive","prose_lower_output":"negative",
            "schematic_prose_position_conflict":True,
            "visible_normal_pairs":[["NEGOUT","NEGRET"],["POSOUT","POSRET"]],
            "visible_input_series_ohm":100000,"visible_feedback_ohm":100000,
            "visible_AC_input_cap_f":.1e-6,"visible_output_series_ohm":1000,
            "bom_100k_quantity":15,"bom_1k_quantity":3,"bom_1N4148_quantity":8,
            "bom_jack_quantity":8,"native_pin_net_export_qualified":False,
            "actual_board_jack_and_polarity_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

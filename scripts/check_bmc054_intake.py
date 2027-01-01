"""Original BMC054 stereo mixer source, literal right volume drawing ambiguity."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from threading import Thread
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call
HASHES={"index.html":"63a523c26cc5ba9c5ad0acdef85f07842e6a6a29ddbe0d1d72f7c45a52cb7503",
        "documentation.pdf":"bf2cb66b2f4cc761d96182e2a171ca311020f438acbae4b93e6aa04aa48a1a33"}
def pinned(directory):
    out={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink() or not p.is_file():raise ValueError("Original source missing")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=d:raise ValueError("Pinned source differs")
        out[n]=raw
    return out

def measure(directory):
    d=pinned(directory)
    flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC054. Stereo Output","Last updated 7-25-2018","These inputs are DC coupled","It is AC coupled",
                   "in reverse with regards to directions","LBUSS","RBUSS","10 ohm resistors and a pair of 47uf capacitors in series",
                   "TL074 2","100K ohm 18","1K ohm 4","B100Kohm stereo pot 5","A100Kohm pot 4","47uf 4",
                   "HL","HR","8 inputs"):
        if phrase not in flat:raise ValueError("Original text differs: "+phrase)
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:response={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                      for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if response["/circuit-graph"]["http"]!=422 or response["/convert"]["http"]!=422:raise ValueError("Unqualified image accepted")
    return {"scope":"BMC054_original_four_input_stereo_mixer_headphone_source_review",
            "source_sha256":HASHES,"source_date":"2018-07-25","schematic_page":2,"bom_page":3,"PCB_page":4,
            "author_pdf":response,"input_count":4,"level_track_ohm":100000,"pan_dual_track_ohm":100000,
            "visible_mix_buses":["LBUSS","RBUSS"],"visible_DC_outputs":["LO","RO"],"visible_AC_headphone_outputs":["HL","HR"],
            "headphone_volume_dual_track_ohm":100000,"headphone_series_ohm":10,"headphone_capacitors_f":[47e-6,47e-6],
            "right_HVOL_drawing":{"signal_line_visually_meets_2_3_near_GND_symbol":True,"2_1_visible_stub_without_clear_connection":True,
                                  "actual_contact_net_assignment_qualified":False,"prose_dual_voltage_divider":True},
            "author_8_input_modification_present_but_not_reconstructed":True,
            "native_pin_graph_and_actual_board_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

"""Original dated BMC021 dual rectifier source and explicit board polarity warning."""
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

HASHES={"index.html":"3355db847f914c371654c66bccaa4e4ddd2ed8b0d58e8d4af5e9f5e3e96257fb",
        "documentation.pdf":"f3cf74c12e2cd349b584c8d1dee70b2f3d68f501ab563d75b22fb12056291e4f"}

def pinned(directory):
    result={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Missing original author asset")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=d:raise ValueError("Original author asset differs")
        result[n]=raw
    return result

def measure(directory):
    original=pinned(directory)
    flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC021. Full Wave Dual Rectifier Documentation","Written November 5th, 2016",
                   "same circuit repeated twice","100K Linear Pot 4","100K ohm 14","200K ohm 12","TL074 2",
                   "1N4148 4","1n4733 4","Jack 6","The -V and +V labels were accidentally reversed",
                   "pad closer to the pots is the positive voltage pad","connect the switch to output 1"):
        if phrase not in flat:raise ValueError("Original document text differs: "+phrase)
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:result={route:call(server.server_address,route,original["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=4","/convert")}
        finally:server.shutdown();t.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:raise ValueError("Unverified image accepted")
    return {"scope":"BMC021_original_dual_rectifier_visible_source_and_board_polarity_warning",
            "source_sha256":HASHES,"document_literal_date":"November 5th, 2016","schematic_page":4,"bom_page":5,"board_erratum_page":6,
            "author_pdf":result,"authored_repeated_channels":2,"visible_first_channel_opamp_pins":[[2,3,1],[6,5,7],[9,10,8],[13,12,14]],
            "visible_channel_resistors_ohm":{"100000":7,"200000":6,"1000":1},"visible_channel_pots":{"100000_linear":2},
            "visible_channel_AC_coupling_capacitors_f":[1e-7,1e-7],"visible_channel_diodes":{"1N4148":2,"1N4733":2},
            "author_zener_limiter_optional":True,"author_suggested_normal_connection":"channel 2 input switch from channel 1 output",
            "power_rails_v":[-12,12],"board_topology_erratum":{"specific_pictured_board_MOTM_silkscreen":"positive and negative labels reversed",
            "author_states_pad_near_pots":"positive","author_states_pad_far_from_pots":"negative","installed_board_revision_and_continuity_verified":False},
            "native_complete_numbered_graph_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

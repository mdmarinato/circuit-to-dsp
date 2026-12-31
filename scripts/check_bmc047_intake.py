"""Exact Barton Balanced Outs original review and documented PCB label warning."""
import argparse,json,subprocess,sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call

HASHES={"index.html":"fa8df491ff4cc1dffa7d373980b591bb4c9732318060eb38340adb739c479371",
        "documentation.pdf":"7ebf00097443b9c10add1454ecbb1c8d4a72d3b01ae524e84f6aabe561f6515d"}

def pinned(directory):
    f={}
    for n,digest in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Missing exact original source")
        b=p.read_bytes()
        if sha256(b).hexdigest()!=digest:raise ValueError("Original source differs")
        f[n]=b
    return f

def measure(directory):
    f=pinned(directory)
    t=subprocess.check_output(["pdftotext","-layout",str(directory/"documentation.pdf"),"-"],text=True,timeout=30)
    if not all(v in t for v in ("BMC047. Balanced Outs.","Last updated 8/31/19","V+ and V- labels backwards",
                               "The four channels are identical","A100K","10Kohm","10uf")):
        raise ValueError("Original revision and warning differ")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            pdf=f["documentation.pdf"]
            result={route:call(server.server_address,route,pdf,"application/pdf")for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if result["/convert"]["http"]==200:raise ValueError("Unqualified original unexpectedly converted")
    return {"scope":"original_BMC047_partial_one_channel_template_and_source_revision_warning",
            "source_sha256":HASHES,"author_doc_revision":"2019-08-31","author_pdf":result,
            "source_schematic_page":2,"author_channel_count":4,"complete_numbered_channel_assignment_qualified":False,
            "manual_visible_template":{"attenuator_orderable_label":"A100K","attenuator_nominal_ohm":100000,
               "buffer":"voltage follower","negative_leg":"unity inverting 10k/10k",
               "each_leg_back_to_back_capacitor_count":2,"each_capacitor_F":10e-6,
               "each_leg_ground_reference_ohm":10000,"each_leg_output_series_ohm":1000},
            "source_documented_MOTM_supply_silkscreen_reversed":True,
            "physical_connector_pin_mapping_and_phantom_tolerance_qualified":False,
            "native_pin_net_export_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

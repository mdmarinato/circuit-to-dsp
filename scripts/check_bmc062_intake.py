"""Exact Barton Simple Blend source, review-only mixed author PDF."""
import argparse,json,subprocess,sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call

HASHES={"index.html":"7dc1d1ed71a33a38363a60371bbd9575d73643d3a6d135875e3eac415389561a",
        "documentation.pdf":"288f4a45fc24bb8ecc3dfe2237a2e96819d311021fbf9a4da45e5d2a72bf04b3"}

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
    if not all(s in t for s in ("BMC062. Simple Blend","100K/50K","1/3 of the input signal","gain at 2.2",
                                 "Labeled as 100K in first run","Additional .01uf capacitors",".1uf","220K resistors")):
        raise ValueError("Exact original depicted values and revision notes differ")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            pdf=f["documentation.pdf"]
            results={route:call(server.server_address,route,pdf,"application/pdf")
                     for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if results["/convert"]["http"]==200:raise ValueError("Unexpected conversion of unqualified source")
    return {"scope":"BMC062_exact_original_source_and_partial_visual_review",
            "source_sha256":HASHES,"author_pdf":results,"source_schematic_page":2,
            "manual_partial_visual":{"channels":2,"each_input_series_ohm":100000,"grounded_wiper_pot_nominal_ohm":100000,
                 "each_summer_input_ohm":100000,"first_feedback_ohm":100000,"second_input_ohm":100000,
                 "second_feedback_ohm":220000,"output_series_ohm":1000,"both_stages_inverting":True},
            "early_PCB_second_feedback_silkscreen_ohm":100000,
            "source_documented_correct_second_feedback_ohm":220000,"installed_feedback_ohm":None,
            "supply_bypass_drawing_F":.01e-6,"supply_bypass_BOM_F":.1e-6,"installed_bypass_F":None,
            "author_unloaded_divider_description_requires_loaded_analysis":True,
            "native_pin_net_export_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

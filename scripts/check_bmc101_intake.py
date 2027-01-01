"""Pin original BMC101 electret input source; retain drawing/BOM differences."""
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
HASHES={"index.html":"e2c653b6141cc961358a4a0f522f4c3456a364d69351da3141101d336b84925f",
        "documentation.pdf":"a117547ea7188f8fcbd270abf936ce1d48dba8c7d9bf08894f85b2d7386d7a2f"}
MIC_LINK="https://www.taydaelectronics.com/microphones/condenser-microphone-1-5k-ohm-1-5v.html"

def pinned(directory):
    out={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink() or not p.is_file():raise ValueError("Original source missing")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=d:raise ValueError("Pinned original differs")
        out[n]=raw
    return out

def measure(directory):
    import fitz
    d=pinned(directory)
    flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC101. Electret Microphone","Last updated March 20, 2023","33K/100K resistors","~5V supply",
                   "gain of -5","TL074 1","Electret Microphone Capsule 1","1N4148 diode 2","5V Zener diode 2",
                   "1N4732, 1N4733 or similar","10K 1","33K 2","47K 1","A1M Potentiometer 2","B100K potentiometer 1",
                   "4.7uf 1","10uf 3","Jack 3"):
        if phrase not in flat:raise ValueError("Original text differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf") as doc:
        if len(doc)!=4 or MIC_LINK not in [q.get("uri")for q in doc[2].get_links()]:raise ValueError("Author component link differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:response={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                      for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();t.join()
    if response["/circuit-graph"]["http"]!=422 or response["/convert"]["http"]!=422:raise ValueError("Unqualified image accepted")
    return {"scope":"BMC101_original_microphone_audio_envelope_gate_source_review",
            "source_sha256":HASHES,"source_date":"2023-03-20","schematic_page":2,"bom_pages":[3,4],"board_drawing_page":4,
            "author_pdf":response,"author_capsule_link":MIC_LINK,"actual_capsule_electroacoustic_model_qualified":False,
            "visible_mic_bias":{"upper_ohm":33000,"lower_ohm":100000,"capsule_series_ohm":33000,"prose_approx_supply_v":5.},
            "visible_second_stage":{"feedback_ohm":47000,"input_ohm":10000,"prose_approx_gain":-5.},
            "resistor_population_discrepancy":{"drawing_fixed_100k":2,"BOM_fixed_100k":0,"drawing_fixed_10k":2,"BOM_fixed_10k":1,"actual_fitted":None},
            "zener_BOM_candidates":["1N4732","1N4733","similar"],"actual_zener_selected":None,
            "visible_outputs":["AUD","ENV","GT"],"visible_release_f":4.7e-6,"visible_potentiometers":["A1M gain","A1M release","B100K gate"],
            "native_pin_graph_and_actual_PCB_continuity_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

"""Original BMC115 source identity and strict raster refusal."""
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
HASHES={"index.html":"66afb9683ece32fc942003a02e5d2d6b847a559b3e263c030095f5199d494a41",
        "documentation.pdf":"f59b7da4fdd075a90799f046f54f4877e88686f9ddbd454946f81ba1f29552a2"}
def pinned(directory):
    out={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Original source missing")
        b=p.read_bytes()
        if sha256(b).hexdigest()!=d:raise ValueError("Pinned source differs")
        out[n]=b
    return out
def measure(directory):
    import fitz
    d=pinned(directory)
    s=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC115. Resonance Loop Low Pass Filter","BMC080 Diode Low Pass Filter","120K resistor in series with a 10uf capacitor","100K resistor forms an attenuator","3mm LED 4","1N4148 14","100pf capacitor","220 ohm pot"):
        if phrase not in s:raise ValueError("Original source text differs: "+phrase)
    with fitz.open(stream=d["documentation.pdf"],filetype="pdf")as doc:
        if len(doc)!=6:raise ValueError("Original page count differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:
            results={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                     for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if results["/circuit-graph"]["http"]!=422 or results["/convert"]["http"]!=422:raise ValueError("Unqualified PDF accepted")
    return {"scope":"BMC115_original_resonance_loop_four_pole_diode_ladder",
        "source_sha256":HASHES,"pages":6,"author_pdf":results,"source_parent":"BMC080",
        "bom_semiconductors":{"TL084":1,"1N4148":14,"2N3904":3,"2N3906":1,"LED":4},
        "drawn_signal_feed_ohm":120000,"prose_second_signal_feed_ohm":100000,
        "drawn_missing_from_bom":{"2200_ohm":1,"100pF":1},
        "physical_installed_values_loop_stability_and_connectivity_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

"""Original BMC030 exterior signal interface source and explicit missing power drawing."""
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

HASHES={"index.html":"b09970506740f6070cc8b8a464fac66ac2b825faf3abf1fcf0f2d663a8a33af0",
        "documentation.pdf":"b24b0772a4e74a1ec996d85bb60762545cae6c959f3b50b9dfa8f981fd41611f"}
def pinned(directory):
    files={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Missing original source")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=d:raise ValueError("Original source differs")
        files[n]=raw
    return files
def measure(directory):
    d=pinned(directory)
    flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for needle in ("BMC030. Guitar Input","Last updated 2-23-2015","minus the power connectors","470K capacitor",
                   "470K resistor","TL074 1","TL072 1","1N4148 2","10uf 5",".1uf 6","470K 1",
                   "1.2K or 1.5K 2","1/4\" Jack 2","REPLACE 1.2K RESISTOR WITH 1.5K"):
        if needle not in flat:raise ValueError("Original document text differs: "+needle)
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:result={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:raise ValueError("Incomplete original source accepted")
    return {"scope":"BMC030_original_visible_guitar_input_return_and_missing_power_drawing",
            "source_sha256":HASHES,"document_literal_date":"2-23-2015","schematic_page":3,"bom_page":5,
            "author_pdf":result,"external_inputs":["IN","R.IN"],"outputs":["A.OUT","ENV","GATE","R.OUT","SQ"],
            "visible_supply_rail_v":12,"author_15V_resistor_option_ohm":{"square_series":1500,"gate_series":1500},
            "visible_12V_resistors_ohm":{"square_series":1200,"gate_series":1200},
            "document_discrepancy_470k":{"prose_first":"capacitor","prose_later":"resistor","BOM":"resistor","drawing":"resistor","physical_fitted":None},
            "visible_controls":{"GAIN":"A1M","E.SENS":"A500K","G.SENS":"B100K","RETURN":"A100K"},
            "visible_input_ac_coupling_f":1e-7,"visible_preamp_output_coupling_f":1e-7,
            "visible_return_series_caps_f":[10e-6,10e-6],"visible_return_caps_negative_terminals_joined":True,
            "visible_envelope_cap_f":10e-6,"visible_envelope_series_minimum_ohm":100,
            "power_connector_and_bypass_wiring_not_shown":True,"actual_jack_numbered_pins_qualified":False,
            "native_complete_graph_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

"""Original BMC042 source, explicit missing PIC firmware and capacitor discrepancy."""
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
HASHES={"index.html":"2265c5fbf7314b9d29eb0be5e571a6b149090d1424d2cecf8d664c155b9a9e69",
        "documentation.pdf":"d09d71c9c25d41cca7c2133a1837edbe9c59d406cb21004d6ed39ba1047f5627"}
def pinned(directory):
    result={}
    for n,d in HASHES.items():
        p=Path(directory)/n
        if p.is_symlink()or not p.is_file():raise ValueError("Missing original source")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=d:raise ValueError("Original source differs")
        result[n]=raw
    return result
def measure(directory):
    d=pinned(directory);flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"documentation.pdf"),"-"],text=True).split())
    for needle in ("BMC042. Single AR.","Last updated 3-7-2016","16 times slower","2.5 volts","33K resistor and .1uf capacitor",
                   "12F683 1","TL072 1","7805 1","1N4148 1","1N60P 1","100K buss, 5 Pin 1",".01uf 3",".1uf 1","10uf 2"):
        if needle not in flat:raise ValueError("Original document differs: "+needle)
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try:result={route:call(server.server_address,route,d["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();t.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:raise ValueError("Incomplete source accepted")
    return {"scope":"BMC042_original_visible_PWM_envelope_and_undelivered_firmware",
            "source_sha256":HASHES,"document_literal_date":"3-7-2016","schematic_page":3,"bom_pages":[3,4],
            "author_pdf":result,"visible_MCU":"PIC12F683P","visible_numbered_MCU_roles":{"1":"5V","2":"Loop","3":"Time","4":"conditioned input","5":"PWM output","6":"Decay pot","7":"Attack pot","8":"GND"},
            "author_nominal_output_range_v":[0,5],"author_nominal_threshold_v":2.5,"author_time_slow_factor":16,
            "PWM_frequency_and_firmware_behavior_measured":False,"firmware_source_or_binary_in_registered_assets":False,
            "visible_PWM_RC":{"resistance_ohm":33000,"capacitance_f":1e-7},
            "visible_ADC_filter_cap_f_each":1e-8,"visible_supply_regulator":"7805",
            "visible_100k_bussed_array_branches":4,"author_allows_four_resistors_instead":True,
            "capacitor_population_discrepancy":{"schematic_0_01uF":5,"BOM_0_01uF":3,"actual_fitted":None},
            "actual_Diode_manufacturer_or_native_graph_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

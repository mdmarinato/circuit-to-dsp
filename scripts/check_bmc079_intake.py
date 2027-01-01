"""Register exact original rise/fall detector schematic and distinct rail variants."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
from threading import Thread

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_super_scanner_intake import Quiet,call

HASHES={"index.html":"75ec3c1066555dc77d892a68fe76fd9f3b3e9ce96ec8a985a657a5bcb0302170",
        "documentation.pdf":"908fd8650d055945fa386eb7d28bfedb7aeb14ac8b0472a2cdccb748862a13d5"}


def pinned(directory):
    result={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing exact author source")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=digest:raise ValueError("Original source differs")
        result[name]=raw
    return result


def measure(directory):
    f=pinned(directory)
    text=subprocess.check_output(["pdftotext","-layout",str(directory/"documentation.pdf"),"-"],text=True,timeout=30)
    flat=" ".join(text.split())
    for phrase in("BMC 079. Rise and Fall Detector","100K input impedance resistor","100K dual gang Threshold pot",
                   "1Meg Time control","Replace all 2.7K resistors with 3.3K","1.2M or 1.5M","A100K Dual Gang Pot"):
        if phrase not in flat:raise ValueError("Original source evidence differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        worker=Thread(target=server.serve_forever,daemon=True);worker.start()
        try:result={route:call(server.server_address,route,f["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();worker.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:
        raise ValueError("Unqualified source accepted")
    return {"scope":"BMC079_original_visible_rise_stay_fall_and_documented_variants",
            "source_sha256":HASHES,"schematic_page":2,"bom_pages":[3,4],"author_pdf":result,
            "visible_input_shunt_ohm":100000,"visible_opamp":"TL074",
            "visible_buffer_pins":[2,3,1],"visible_RISE_pins":[6,5,7],
            "visible_FALL_pins":[9,10,8],"visible_STAY_pins":[13,12,14],
            "visible_threshold_min_series_ohm":220,"visible_threshold_dual_rheostat_total_ohm":100000,
            "visible_threshold_rail_resistors_ohm":[1000000,1000000],
            "visible_time_min_series_ohm":100,"visible_time_rheostat_total_ohm":1000000,
            "visible_time_cap_f":.1e-6,"visible_stay_reference_divider_ohm":[100000,1000],
            "visible_stay_diode_OR_shunt_ohm":100000,
            "visible_gate_divider_ohm":[2700,2200],"visible_supply_rails_v":[-12,12],
            "documented_15v_variant":{"gate_series_ohm":3300,"optional_threshold_rail_resistor_ohm":[1200000,1500000]},
            "actual_dual_gang_taper_and_matching_qualified":False,
            "native_pin_net_export_qualified":False,"actual_gate_timing_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

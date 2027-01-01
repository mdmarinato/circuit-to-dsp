"""Pin the original diode ladder low-pass source and preserve rail capacitor conflicts."""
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

HASHES={"index.html":"6a29c9119b9a093f35d242e95e0faf88d21b90555bbd88d5d341bd7cb5483d6e",
        "documentation.pdf":"7dffd64e311f2124b39483e061b54436ca529f4ec6363362a3fe9e67b2d92915"}


def pinned(directory):
    result={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing original source")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=digest:raise ValueError("Original source differs")
        result[name]=raw
    return result


def measure(directory):
    source=pinned(directory)
    flat=" ".join(subprocess.check_output(["pdftotext","-layout",str(directory/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC 080. Diode Ladder Low Pass Filter","4-pole low-pass filter",
                   "1N4148 14","2N3904 3","2N3906 1",".01uf 2",".1uf 4","10uf 7",
                   "further filtered at the TL071's power rails by .01uf capacitors"):
        if phrase not in flat:raise ValueError("Source prose/BOM differs: "+phrase)
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:result={route:call(server.server_address,route,source["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=3","/convert")}
        finally:server.shutdown();thread.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:
        raise ValueError("Unqualified scan accepted")
    return {"scope":"BMC080_original_diode_ladder_visible_paths_and_discrepancies",
            "source_sha256":HASHES,"schematic_page":3,"prose_page":4,"bom_page":5,"author_pdf":result,
            "visible_rails_v":[-12,12],"15v_build_untested_by_author":True,
            "visible_diode_count":14,"visible_diode_columns":2,"diodes_per_column":7,
            "visible_ladder_cross_caps_f":[.1e-6]*4,"BOM_diode_type":"1N4148 or other small switching diode",
            "visible_BJT_counts":{"2N3904":3,"2N3906":1},"visible_opamp":"TL071P",
            "visible_input_series":[100000,10e-6],"visible_input_bias_ohm":[10000,1000],
            "visible_output_coupling_caps_f":[10e-6]*2,"visible_differential_gain_resistors_ohm":[10000,470000],
            "visible_resonance_series_ohm":6800,"visible_resonance_rheostat_ohm":50000,
            "visible_resonance_coupling_cap_f":10e-6,"visible_output_series_ohm":1000,
            "visible_cutoff_mix_ohm":{"cutoff":100000,"CV1":47000,"CV2":100000,"trim":100000,"negative_offset":150000,"ground":1000},
            "rail_bypass_source_conflict":{"schematic_f_each":.1e-6,"prose_and_BOM_f_each":.01e-6,"actual_fitted_value":None},
            "visible_supply_filter_series_ohm":10,"visible_supply_bulk_cap_f_each":10e-6,
            "actual_fitted_diode_and_transistor_package_mapping_qualified":False,
            "native_pin_net_export_qualified":False,"actual_current_ladder_and_resonance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

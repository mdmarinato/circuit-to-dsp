"""Pin BMC086 original high-pass source and distinguish its documented conflicts."""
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

HASHES={"index.html":"8c51b2e671085d0b4423f36485d1733748c778defa5dfa7d6268342a3b4c8668",
        "documentation.pdf":"e5e74d3036125f6e4c117a10f01f84307a929753fee05baf955b157114f0c2ee"}


def pinned(directory):
    result={}
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if p.is_symlink()or not p.is_file():raise ValueError("Missing exact author asset")
        raw=p.read_bytes()
        if sha256(raw).hexdigest()!=digest:raise ValueError("Original source differs")
        result[name]=raw
    return result


def measure(directory):
    source=pinned(directory)
    text=" ".join(subprocess.check_output(["pdftotext","-layout",str(directory/"documentation.pdf"),"-"],text=True).split())
    for phrase in ("BMC 086. Diode High Pass VCF","4-pole high pass filter","Cutoff CV Inputs",
                   "one does not","TL074 2","1N4148 32",".047uf 4","10uf 3","Jacks 3",
                   "untested with +/-15V systems","120K or 150K"):
        if phrase not in text:raise ValueError("Source text differs: "+phrase)
    page=source["index.html"].decode("latin1")
    if "Compatable in +/-12V or +/-15V systems" not in page:
        raise ValueError("Exact project summary differs")
    with HTTPServer(("127.0.0.1",0),Quiet)as server:
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:result={route:call(server.server_address,route,source["documentation.pdf"],"application/pdf")
                    for route in ("/circuit-graph","/schematic-review?page=2","/convert")}
        finally:server.shutdown();thread.join()
    if result["/circuit-graph"]["http"]!=422 or result["/convert"]["http"]!=422:
        raise ValueError("Unqualified image schematic accepted")
    return {"scope":"BMC086_original_four_stage_diode_high_pass_and_source_conflicts",
            "source_sha256":HASHES,"schematic_page":2,"bom_pages":[3,4],"author_pdf":result,
            "visible_rails_v":[-12,12],"author_index_claims_15v_compatible":True,"BOM_15v_untested":True,
            "optional_15v_freq_wiper_resistor_ohm":[120000,150000],
            "CV_inputs_prose_count":2,"CV_wirepads_visible":["CVIN"],"BOM_jacks":3,
            "input_prose_AC_coupled":True,"visible_entry_series_resistor_ohm":470000,
            "visible_entry_cap_before_first_amplifier":False,
            "visible_first_feedback_parallel":[100000,100e-12],"visible_resonance_feedback_series_ohm":470000,
            "visible_resonance_pot_total_ohm":100000,"visible_resonance_type":"C100K",
            "visible_opamp_packages":2,"visible_opamp_signal_sections":8,
            "visible_diode_columns":4,"visible_diodes_per_column":8,"visible_diode_count":32,
            "visible_coupling_caps_f":[.047e-6]*4,"visible_output_coupling_cap_f":10e-6,
            "visible_output_amp_resistors_ohm":[100000,470000],"visible_output_series_ohm":1000,
            "visible_cutoff_mixer_input_ohm":[100000,100000],"visible_cutoff_mixer_feedback_ohm":22000,
            "visible_cutoff_inverter_ohm":[100000,100000],
            "source_package_unit_membership_not_obtained":True,"native_pin_net_export_qualified":False,
            "actual_diode_bias_and_resonance_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

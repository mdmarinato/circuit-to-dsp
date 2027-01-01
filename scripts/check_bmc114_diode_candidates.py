"""Manufacturer candidate bounds kept separate from generic conditional models."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HASHES={"tipsemi-1n60p.pdf":"d2114ed4e4d04a358f06cc5c13bd0a48aebfb8a926f9bab3494e46993b7849b2",
        "vishay-1n4728a.pdf":"eb8913e493841b5d9e32c25ee452764810d6a2acb8f800203f8953df28203f79"}
def measure(directory):
    for name,digest in HASHES.items():
        p=Path(directory)/name
        if not p.is_file()or p.is_symlink()or sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError("Candidate document differs")
    raw=" ".join(subprocess.check_output(["pdftotext","-layout",str(Path(directory)/"vishay-1n4728a.pdf"),"-"],text=True).split())
    for phrase in ("1N4733A 5.1 49 1 10 1 7 550 890 178","IF = 200 mA VF 1.2 V","Rev. 2.7, 07-Nov-2024"):
        if phrase not in raw:raise ValueError("Zener source condition differs")
    ladder=json.loads((ROOT/"database/source-revision-audits/bmc114-loaded-ladder-1050.json").read_text())
    zener=json.loads((ROOT/"database/source-revision-audits/bmc114-zener-feedback-1052.json").read_text())
    peak_ladder=max(max(q["expected_diode_current_a"])for q in ladder["rows"])
    peak_zener=max(max(0.,(abs(q["expected_v"][1]-q["expected_v"][0])-5.1-q["generic_forward_v"])/q["generic_pair_series_ohm"])for q in zener["rows"])
    return {"scope":"BMC114_distinct_manufacturer_candidate_test_conditions_not_fitted_laws",
          "candidate_sha256":HASHES,
          "tipsemi_1N60P_visual_raster_page":1,"tipsemi_1N60P":{"package":"DO-35","junction_class":"silicon Schottky",
             "repetitive_peak_reverse_v":45,"min_forward_a_at_1v":.004,"max_reverse_a_at_10v":50e-6,"max_capacitance_f_at_1mhz_1v":1e-12},
          "vishay_1N4733A":{"source_suffix":"A","nominal_zener_v_at_49mA":5.1,"voltage_tolerance_fraction":.05,
             "zener_test_a":.049,"knee_test_a":.001,"typical_impedance_ohm_at_49mA_1kHz":7,
             "max_knee_impedance_ohm_at_1mA_1kHz":550,"max_forward_v_at_200mA":1.2},
          "original_unsuffixed_zener_label":"1N4733","generic_ladder_peak_conditional_a":peak_ladder,
          "generic_zener_peak_conditional_a":peak_zener,
          "generic_zener_below_candidate_knee_test_current":peak_zener<.001,
          "actual_vendor_grade_dynamic_laws_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

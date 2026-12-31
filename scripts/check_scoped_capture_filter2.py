"""Independent translated AC rehearsal for two exact LP Filter2 profiles only."""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.check_len_filter2_joint_finite import finite_deck
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes, TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.scoped_capture_models import FILTER2_Q02, FILTER2_Q08
from scripts.scoped_capture_phasor_rehearsal import compare_phasors

TONES = ((290, 12830), (1010, 14390))


def measure(directory, model_path):
    switch_review(directory)
    model = translate_linear_poly(model_bytes(model_path, TL074_SHA))
    freq = sorted(f for fs in TONES for f in fs)
    rows = []
    for adapter, q in ((FILTER2_Q02, .2), (FILTER2_Q08, .8)):
        refs = ac_responses({str(d): finite_deck(model, (True, True), d,
               (("lp", .8, q, .25), ("lp", .8, q, .25)), 1000, 100000, 12)
               for d in (0, 1)}, freq, probes=("out1", "out2"))
        rows.append({"Q_resistance_fraction": q, **compare_phasors(adapter, TONES, refs)})
    return {"scope": "synthetic_independent_translated_Filter2_LP_AC_steady_state_rehearsal",
            "translated_model_input_sha256": TL074_SHA, "profiles": rows,
            "short_settle_qualified": False, "transient_qualified": False, "DC_offset_qualified": False,
            "whole_circuit_DSP_qualified": False, "hardware_verified": False,
            "original_vendor_model_qualified": False, "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tl074", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(measure(a.directory, a.tl074), sort_keys=True, separators=(",", ":"), allow_nan=False))

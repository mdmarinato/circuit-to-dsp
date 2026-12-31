"""Synthetic independent translated-model AC rehearsal of the exact fixed Adder."""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.check_len_adder_signal_reference import checked_source, model_bytes, TL072_SHA, TL074_SHA, deck, PROBES
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.spice_decks import ac_responses
from scripts.scoped_capture_adder import RAIL, BOUNDARY
from scripts.scoped_capture_models import ADDER
from scripts.scoped_capture_phasor_rehearsal import compare_phasors

# Distinct frequencies on every input, disjoint from CP301 CSV runner tones.
TONES = ((370, 4320), (710, 5630), (1210, 7460), (1610, 9120), (2130, 10510), (3130, 12610))


def measure(directory, path72, path74):
    coverage = checked_source(directory)
    if coverage["observed_contact_count"] != 176:
        raise ValueError("Source ledger differs.")
    m72 = translate_linear_poly(model_bytes(path72, TL072_SHA))
    m74 = translate_linear_poly(model_bytes(path74, TL074_SHA))
    freq = sorted(f for fs in TONES for f in fs)
    refs = ac_responses({str(d): deck(m74, m72, (True,)*6, d+1, RAIL,
                        source_ohm=BOUNDARY[0], loads=BOUNDARY[1:]) for d in range(6)}, freq, probes=PROBES)
    return {**compare_phasors(ADDER, TONES, refs),
            "translated_model_input_sha256": {"tl072": TL072_SHA, "tl074": TL074_SHA}}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tl072", type=Path, required=True)
    p.add_argument("--tl074", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(measure(a.directory, a.tl072, a.tl074), sort_keys=True, separators=(",", ":"), allow_nan=False))

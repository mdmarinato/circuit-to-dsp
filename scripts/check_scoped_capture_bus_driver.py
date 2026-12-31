"""Synthetic independent translated-model AC rehearsal of six Bus Driver observations."""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.check_len_bus_driver_host import (source_review, audit, model_bytes,
    TL074_SHA, translate_linear_poly, vendor_deck, ac_responses, OUT_PROBES)
from scripts.scoped_capture_bus_driver import RAIL, MASK, CLOSED, SOURCE_OHM
from scripts.scoped_capture_models import BUS_DRIVER
from scripts.scoped_capture_phasor_rehearsal import compare_phasors

# New disjoint tones relative to the earlier CSV runner holdout.
TONES = ((570, 4720), (2070, 7320))


def measure(directory, model_path):
    audit(source_review(directory)["ledger"])
    model = translate_linear_poly(model_bytes(model_path, TL074_SHA))
    freq = sorted(f for fs in TONES for f in fs)
    refs = ac_responses({str(d): vendor_deck(model, MASK, CLOSED, d, SOURCE_OHM, RAIL)
                        for d in (0, 1)}, freq, probes=OUT_PROBES)
    return {**compare_phasors(BUS_DRIVER, TONES, refs, extra_swapped_order=(2, 3, 0, 1, 5, 4)), "translated_model_input_sha256": TL074_SHA,
            "actual_power_qualified": False, "bus_interaction_qualified": False,
            "gate_threshold_qualified": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tl074", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(measure(a.directory, a.tl074), sort_keys=True, separators=(",", ":"), allow_nan=False))

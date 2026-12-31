"""Additional 48 fixed input masks, same explicit open-detector ideal source."""
import argparse
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import check_len_mixer2_ideal as core

ADDITIONAL=tuple(m for m in itertools.product((False,True),repeat=6) if m not in core.PATTERNS)


def measure(directory):
    source=core.source_review(directory)
    if source["coverage"]["observed_contact_count"]!=226:raise ValueError("Original ledger not confirmed.")
    cases=list(itertools.product(ADDITIONAL,(False,True),core.FRACTIONS,range(6)))
    actual=core.ac_responses({str(i):core.deck(mask,patched,q,driver)
                              for i,(mask,patched,q,driver) in enumerate(cases)},core.FREQS,probes=core.PROBES)
    rows=[]
    for i,(mask,patched,q,driver) in enumerate(cases):
        ref=np.asarray(actual[str(i)]);target=core.expected(mask,patched,q,driver)
        err=float(np.max(abs(ref-target)))
        rows.append({"jack_patched":mask,"output1_patched":patched,"pot_resistance_fractions":q,"driver":driver,
                     "max_complex_error_v":err,"pass":err<=core.LIMIT})
    return {"scope":"additional_ideal_dual_mixer_signal_AC_explicit_open_detector_only","frequency_hz":core.FREQS,
            "previous_mask_count":len(core.PATTERNS),"additional_input_masks":ADDITIONAL,"pot_resistance_fractions":core.FRACTIONS,
            "external_source_ohm":core.SOURCE_R,"output_fixture_load_ohm":core.LOAD,"probes":core.PROBES,"limit_v":core.LIMIT,
            "basis_cases":len(rows),"AC_probe_observations":len(rows)*len(core.FREQS)*len(core.PROBES),
            "passed":sum(v["pass"] for v in rows),"max_error_v":max(v["max_complex_error_v"] for v in rows),
            "results":rows,"detector_diode_condition":"explicit open diagnostic, not actual conduction",
            "all_input_masks_covered_with_previous_receipt":len(ADDITIONAL)+len(core.PATTERNS)==64,
            "actual_TL074_qualified":False,"actual_indicator_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),separators=(",",":"),allow_nan=False))

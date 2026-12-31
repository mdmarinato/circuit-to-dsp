"""Complementary 48 finite masks, same frozen 3/4 fit and holdout grid."""
import argparse
import itertools
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_fit_holdout import measure as holdout
from scripts.check_len_mixer2_ideal import PATTERNS

ADDITIONAL=tuple(m for m in itertools.product((False,True),repeat=6) if m not in PATTERNS)


def measure(directory,model_path):
    r=holdout(directory,model_path,patterns=ADDITIONAL)
    r["scope"]="frozen_open_detector_mixer2_finite_3_4_complementary_masks_holdout"
    r["all_input_masks_covered_with_previous_receipt"]=len(ADDITIONAL)+len(PATTERNS)==64
    r["previous_mask_count"]=len(PATTERNS)
    return r


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--tl074",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory,a.tl074),separators=(",",":"),allow_nan=False))

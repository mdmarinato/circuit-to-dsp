"""Document the author's named Tascam DB25 convention, not native board mapping."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc094_intake import pinned

PRIOR="274b04a208af613c4160011bdcf5f273aa9b77c26db8c410c36a8467846b6088"
TASCAM_SHA="447ce0f5ebf15653d6d38d09ec8b2f4ff109cbab5dd066227ee1b16720728fef"
# Literal visual reading of page 2: (hot, cold, ground), not PCB routing.
PIN_TABLE=((24,12,25),(10,23,11),(21,9,22),(7,20,8),
           (18,6,19),(4,17,5),(15,3,16),(1,14,2))


def validate_pin_table(rows):
    if len(rows)!=8 or tuple(tuple(row) for row in rows)!=PIN_TABLE:
        raise ValueError("Candidate reference differs from reviewed drawing")
    pins=[pin for row in rows for pin in row]
    if len(set(pins))!=24 or set(pins)!=set(range(1,26))-{13}:
        raise ValueError("Missing or duplicated numbered contact")


def measure(directory):
    raw=(ROOT/"database/source-revision-audits/bmc094-intake-709.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR:
        raise ValueError("Original source receipt differs")
    pinned(directory)
    p=Path(directory)/"tascam-studio-bridge-spec.pdf"
    if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=TASCAM_SHA:
        raise ValueError("Require exact official Tascam pinout source")
    text=subprocess.check_output(["pdftotext","-f","2","-l","2","-layout",str(p),"-"],text=True,timeout=30)
    if "TASCAM DB-25 Pinout Standard ( AES59-2012 compliant)" not in text:
        raise ValueError("Reference drawing title differs")
    validate_pin_table(PIN_TABLE)
    return {"scope":"BMC094_author_named_Tascam_standard_candidate_reference_only",
            "prior_receipt_sha256":PRIOR,"tascam_sha256":TASCAM_SHA,"tascam_page":2,
            "reference_channels":[{"channel":i+1,"hot":row[0],"cold":row[1],"ground":row[2]}
                                  for i,row in enumerate(PIN_TABLE)],
            "reference_drawing_unassigned_pin":13,"assigned_contact_count":24,
            "author_DB25_native_mapping_obtained":False,"physical_PCB_connector_and_continuity_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))

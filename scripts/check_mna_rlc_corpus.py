"""Frozen inductive example population, separate from the fixed R/C audit."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess

from scripts import check_mna_example_corpus as rc
from scripts import check_mna_reduction as audit

ROOT = rc.ROOT
MANIFEST = ROOT / "tests/fixtures/mna_rlc_example_corpus.json"
SCOPE = "frozen repository examples; separate ideal inductive R/L/C offline cross-audit"


def population(root, manifest, source_bytes):
    if manifest.get("schema") != "circuit2dsp-mna-rlc-example-corpus-v1":
        raise ValueError("Unknown inductive corpus schema.")
    if sha256(source_bytes).hexdigest() != manifest["source_manifest_sha256"]:
        raise ValueError("Frozen source population manifest digest changed.")
    sources = rc.population(root, json.loads(source_bytes))
    cases = manifest["cases"]
    names = [case["name"] for case in cases]
    source_names = {case["name"] for case, _ in sources}
    if len(set(names)) != len(names) or set(names) != source_names:
        raise ValueError("Inductive population differs from frozen source membership.")
    overlay = {case["name"]: case for case in cases}
    verified = []
    for source, data in sources:
        case = overlay[source["name"]]
        kinds = set(source["kinds"])
        expected = "eligible" if "l" in kinds and kinds <= {"r","l","c"} else "out_of_scope"
        if case["eligibility"] != expected:
            raise ValueError(f"Inductive classification changed: {case['name']}")
        if expected == "eligible":
            probes = case.get("probes", [])
            branch_pins = case.get("branch_pins", {})
            if (not probes or len(set(probes)) != len(probes)
                    or not any(p.startswith("inductor:") for p in probes)
                    or set(branch_pins) != {p for p in probes if p.startswith(("capacitor:", "inductor:"))}
                    or any(len(pins)!=2 or pins[0]==pins[1] for pins in branch_pins.values())):
                raise ValueError(f"Missing or duplicated declared branch evidence: {case['name']}")
        elif "probes" in case or "branch_pins" in case:
            raise ValueError(f"Excluded case cannot declare successful probes: {case['name']}")
        verified.append(({**{key:value for key,value in source.items() if key != "probes"}, **case}, data))
    return verified


def receipt_matches(case, result):
    probes = result.get("probes", {})
    if (result.get("input_sha256") != case["sha256"]
            or set(probes) != set(case["probes"])
            or result.get("product", {}).get("passed") is not True):
        return False
    for name, probe in probes.items():
        current = name.startswith("inductor:")
        key = "peak_abs_error_a_per_v" if current else "peak_abs_error_v_per_v"
        other = "peak_abs_error_v_per_v" if current else "peak_abs_error_a_per_v"
        error = probe.get(key)
        if (probe.get("passed") is not True or not isinstance(error,(int,float))
                or isinstance(error,bool) or not math.isfinite(error) or error < 0 or other in probe):
            return False
        if name in case["branch_pins"] and [probe.get("positive"),probe.get("negative")] != case["branch_pins"][name]:
            return False
    return True


def run(root=ROOT, manifest=None, source_bytes=None, *, native_float=False):
    manifest = json.loads(MANIFEST.read_text()) if manifest is None else manifest
    source_bytes = rc.MANIFEST.read_bytes() if source_bytes is None else source_bytes
    verified = population(root, manifest, source_bytes)
    rows = []
    counts = {"passed": 0, "failed": 0, "blocked": 0, "out_of_scope": 0}
    for case, data in verified:
        row = {k: case[k] for k in ("name","sha256","kinds","eligibility")}
        if case["eligibility"] == "out_of_scope":
            try:
                audit.checked_rlc_model(data)
            except ValueError:
                row.update(status="out_of_scope",reason="no inductor or unsupported element kinds")
            else:
                row.update(status="failed",reason="inductive scope accepted an excluded example")
        else:
            try:
                result = audit.run_native(data,rlc=True) if native_float else audit.run_rlc(data)
                row["audit"] = result
                status = result.get("status")
                if status == "passed":
                    if receipt_matches(case,result) and (not native_float or rc.native_receipt_passed(result)):
                        row["status"] = "passed"
                    else:
                        row.update(status="failed",reason="identity, probe coverage or units mismatch")
                elif status in {"blocked","failed"}:
                    row["status"] = status
                else:
                    row.update(status="failed",reason="unknown audit status")
            except (ValueError,OSError,subprocess.SubprocessError) as exc:
                row.update(status="blocked",reason=str(exc))
        counts[row["status"]] += 1
        rows.append(row)
    eligible = sum(case["eligibility"]=="eligible" for case,_ in verified)
    passed = counts["passed"]==eligible and counts["out_of_scope"]==len(verified)-eligible
    return {"scope":SCOPE,"status":"passed" if passed else "incomplete",
            "population":len(verified),"eligible":eligible,"counts":counts,"cases":rows,
            "native_float32_requested":native_float}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native",action="store_true",help="Require standalone native float32 receipts in addition to JS")
    args = parser.parse_args()
    try:
        result=run(native_float=args.native)
    except (ValueError,OSError,KeyError,TypeError) as exc:
        result={"scope":SCOPE,"status":"blocked","reason":str(exc)}
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="passed" else 1)


if __name__=="__main__":
    main()

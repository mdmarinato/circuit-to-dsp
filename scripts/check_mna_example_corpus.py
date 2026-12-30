"""Reproduce the frozen, bounded MNA audit over the repository examples."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from circuit2dsp.kicad_spice import read_uploaded_netlist
from scripts import check_mna_reduction as audit

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests/fixtures/mna_rc_example_corpus.json"
SCOPE = "frozen repository examples; bounded offline R/C implementation audit, not hardware evidence"


def population(root, manifest):
    """Verify every identity and classification before any numerical work."""
    if manifest.get("schema") != "circuit2dsp-mna-example-corpus-v1":
        raise ValueError("Unknown corpus schema.")
    cases = manifest["cases"]
    names = [case["name"] for case in cases]
    if (len(names) != len(set(names)) or not names
            or any(Path(name).name != name or not name.endswith(".cir") for name in names)):
        raise ValueError("Malformed or duplicated corpus case.")
    examples = root / "examples"
    observed = {path.name for path in examples.glob("*.cir")}
    if observed != set(names):
        raise ValueError(f"Corpus population drift: missing={sorted(set(names)-observed)}, "
                         f"unlisted={sorted(observed-set(names))}")
    verified = []
    for case in cases:
        path = examples / case["name"]
        data = path.read_bytes()
        if sha256(data).hexdigest() != case["sha256"]:
            raise ValueError(f"Corpus input digest changed: {case['name']}")
        kinds = sorted({part["kind"] for part in read_uploaded_netlist(data)["components"]})
        if kinds != case["kinds"]:
            raise ValueError(f"Corpus input model classification changed: {case['name']}")
        expected = case["eligibility"]
        if expected == "eligible":
            if not set(kinds) <= {"r", "c"} or not case.get("probes"):
                raise ValueError(f"Malformed eligible case: {case['name']}")
        elif expected == "out_of_scope":
            if not set(kinds) - {"r", "c"} or "probes" in case:
                raise ValueError(f"Malformed exclusion: {case['name']}")
        else:
            raise ValueError(f"Unknown eligibility: {case['name']}")
        verified.append((case, data))
    return verified


def native_receipt_passed(result):
    probes = [*result.get("probes",{}).values(), result.get("product",{})]
    return bool(result.get("native_float32_limits")) and all(
        probe.get("native_float32",{}).get("passed") is True for probe in probes
    )


def run(root=ROOT, manifest=None, *, native_float=False):
    manifest = json.loads(MANIFEST.read_text()) if manifest is None else manifest
    verified = population(root, manifest)
    rows = []
    counts = {"passed": 0, "failed": 0, "blocked": 0, "out_of_scope": 0}
    for case, data in verified:
        row = {k: case[k] for k in ("name", "sha256", "kinds", "eligibility")}
        if case["eligibility"] == "out_of_scope":
            # Only this explicit and byte-pinned model stratum may be excluded.
            try:
                audit.checked_model(data)
            except ValueError:
                row.update(status="out_of_scope", reason="element kinds outside fixed R/C scope")
            else:
                row.update(status="failed", reason="scope gate accepted an excluded example")
        else:
            try:
                result = audit.run_native(data) if native_float else audit.run(data)
                row["audit"] = result
                status = result.get("status")
                if status == "passed":
                    probes = result.get("probes", {})
                    if (result.get("input_sha256") != case["sha256"]
                            or set(probes) != set(case["probes"])
                            or not all(probe.get("passed") is True for probe in probes.values())
                            or result.get("product", {}).get("passed") is not True
                            or (native_float and not native_receipt_passed(result))):
                        row.update(status="failed", reason="audit receipt identity or probe coverage mismatch")
                    else:
                        row["status"] = "passed"
                elif status in {"blocked", "failed"}:
                    row["status"] = status
                else:
                    row.update(status="failed", reason="unknown audit status")
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                row.update(status="blocked", reason=str(exc))
        counts[row["status"]] += 1
        rows.append(row)
    expected_eligible = sum(case["eligibility"] == "eligible" for case, _ in verified)
    expected_excluded = len(verified) - expected_eligible
    return {"scope": SCOPE, "status": "passed" if (
        counts["passed"] == expected_eligible and counts["out_of_scope"] == expected_excluded
        and not counts["failed"] and not counts["blocked"]
    ) else "incomplete", "population": len(verified), "eligible": expected_eligible,
        "counts": counts, "cases": rows, "native_float32_requested": native_float}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native",action="store_true",help="Require standalone native float32 receipts in addition to JS")
    args = parser.parse_args()
    try:
        result = run(native_float=args.native)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        result = {"scope": SCOPE, "status": "blocked", "reason": str(exc)}
    print(json.dumps(result, indent=2, allow_nan=False))
    raise SystemExit(0 if result["status"] == "passed" else 1)


if __name__ == "__main__":
    main()

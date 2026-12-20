"""Measure automatic exports and audit reviewed Studio models separately."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from circuit2dsp.bmc011 import conversion as bmc011_reference
from circuit2dsp.circuit_catalog import studio_records
from circuit2dsp.converter import analyze
from circuit2vult.automatic import convert
from circuit2vult.validate import UnverifiedBlock
from scripts.build_library import switch_positions
from scripts.build_live import MODELS, OUTPUT, bundle

PDF_REFERENCES = {"vector_rc.pdf": "rc_low_pass.cir", "loaded_rc_multipage.pdf": "loaded_rc.cir"}
KORG_PDF = "monotron_DELAY_sch.pdf"
# These reviewed models do not result from automatic circuit reconstruction.
REVIEWED = {
    "bmc011": ("bmc011_wave_animator", "Pin deck transient, mixer and LFO checks against ngspice",
               "check_bmc011.py"),
    "differential-drive": ("differential_drive", "Matched NPN pair transients against the supplied SPICE deck",
                           "check_drive.py"),
    "relaxation-oscillator": ("falstad_oscillator", "Frequency and waveform against saved CircuitJS traces",
                              "check_falstad_oscillator.cjs"),
    "monotron-delay": ("monotron_delay", "PDF parameter extraction into a behavioral template and probe checks",
                       "check_monotron.cjs"),
    "cgs26": ("cgs26", "Ideal voltage selection only", "check_cgs26.cjs"),
}
ERRORS = (UnverifiedBlock, ValueError, KeyError, OSError, RuntimeError, subprocess.SubprocessError)


def automatic_case(path, destination):
    case = {}
    reference = None
    try:
        case["input_sha256"] = sha256(path.read_bytes()).hexdigest()
        if path.suffix.lower() == ".pdf":
            if path.name not in PDF_REFERENCES:
                raise ValueError("No independent netlist registered for this PDF.")
            reference = path.with_name(PDF_REFERENCES[path.name])
            case["reference_file"] = reference.name
        result = convert(path, destination, reference)
        case.update(result)
    except ERRORS as exc:
        case.update(status="unverified", reason=str(exc))
    return case


def measure(directory, records=()):
    """Reuse the measurements of file-backed library entries for the exact same inputs."""
    results = {}
    studio = {}
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        for path in sorted(directory.iterdir()):
            if path.name == KORG_PDF:
                continue
            if path.suffix.lower() in {".cir", ".pdf"}:
                results[path.name] = automatic_case(path, work / path.name)
            elif path.suffix.lower() == ".sp" and path.name != "differential_drive.sp":
                results[path.name] = {"status": "unverified", "reason": "No SPICE deck check registered."}
        for item in records:
            key = item["id"]
            if key in studio:
                raise ValueError(f"Duplicate Studio id {key}.")
            info = studio[key] = {"source_asset": item["source_asset"], "mode": item["mode"]}
            if key in REVIEWED:
                info["reviewed_model"] = key
            if "netlist" not in item:
                if key not in REVIEWED:
                    raise ValueError(f"No verification path for {key}.")
                continue
            # studio_records already verifies that each .cir matches the stored netlist.
            if item["source_asset"].endswith(".cir"):
                name = Path(item["source_asset"]).name
                if name not in results or ROOT / item["source_asset"] != directory / name:
                    raise ValueError(f"Missing bundled input for {key}.")
                info["automatic_cases"] = [name]
            else:
                info["automatic_cases"] = []
            variants = list(switch_positions(item)) if item.get("switches") else []
            if not info["automatic_cases"]:
                variants.insert(0, item)
            for variant in variants:
                name = "studio/" + variant["id"] + ".cir"
                if name in results or Path(name).parent != Path("studio"):
                    raise ValueError(f"Invalid or duplicate Studio case {name}.")
                source = work / name
                source.parent.mkdir(exist_ok=True)
                source.write_text(variant["netlist"])
                result = automatic_case(source, work / "exports" / name)
                result["scope"] = "isolated branch" if key == "monotron-delay" else "Studio setting"
                results[name] = result
                info["automatic_cases"].append(name)
    counts = Counter(case["status"] for case in results.values())
    passed = bool(results) and counts["passed"] == len(results)
    return {"passed": passed, "total": len(results), "counts": dict(counts),
            "hardware": "not_run", "cases": results, "studio": studio}


def check_reviewed(item):
    key = item["id"]
    model, scope, script = REVIEWED[key]
    source = ROOT / "web/references" / (model + ".vult")
    check = {"automatic_topology": "not_run", "scope": scope, "source": str(source.relative_to(ROOT))}
    try:
        check["source_sha256"] = sha256(source.read_bytes()).hexdigest()
        if key == "monotron-delay":
            pdf = ROOT / "examples" / KORG_PDF
            result = analyze(pdf)
            check["input_sha256"] = result["digest"]
            if result["kind"] != "reference" or result["source"] != source.read_text():
                raise ValueError("Generated behavioral model differs from the reviewed source.")
        elif key == "bmc011":
            card = bmc011_reference()["card"]
            check["netlist_sha256"] = card["netlist_sha256"]
            if card["vult_sha256"] != check["source_sha256"]:
                raise ValueError("The BMC011 reference differs from the checked model.")
        elif key in {"differential-drive", "relaxation-oscillator"}:
            asset = ROOT / item["source_asset"]
            check["input_sha256"] = sha256(asset.read_bytes()).hexdigest()
            if key == "differential-drive" and asset != ROOT / "examples/differential_drive.sp":
                raise ValueError("The drive deck differs from the ngspice test input.")
            if key == "relaxation-oscillator":
                trace = json.loads((ROOT / "web/references/falstad-oscillator.json").read_text())
                params = parse_qs(urlsplit(trace["falstad"]["source"]).query)
                if params.get("ctz") != [asset.read_text().strip()]:
                    raise ValueError("The saved CircuitJS trace refers to a different circuit.")
        check["script"] = "scripts/" + script
        runtime = sys.executable if script.endswith(".py") else os.environ.get("NODE", "node")
        command = [runtime, ROOT / "scripts" / script]
        run = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
        check["status"] = "passed" if run.returncode == 0 else "failed"
        check["evidence"] = (run.stdout + run.stderr).strip()
    except ERRORS as exc:
        check.update(status="unverified", reason=str(exc))
    return check


def bundled_report():
    try:
        records = studio_records()
        report = measure(ROOT / "examples", records)
    except ERRORS as exc:
        report = measure(ROOT / "examples")
        report.update(passed=False, reason=str(exc))
        return report
    reviewed = report["reviewed_models"] = {
        item["id"]: check_reviewed(item) for item in records if item["id"] in REVIEWED
    }
    try:
        if missing := PDF_REFERENCES.keys() - report["cases"].keys():
            raise ValueError(f"Missing bundled PDFs: {sorted(missing)}")
        if set(reviewed) != set(REVIEWED) or {entry[0] for entry in REVIEWED.values()} != set(MODELS):
            raise ValueError("Studio and the reviewed model checks have different coverage.")
    except ValueError as exc:
        report.update(passed=False, reason=str(exc))
    try:
        if OUTPUT.read_text() != bundle():
            raise ValueError("Run python scripts/build_live.py to refresh the compiled models.")
        report["compiled_bundle"] = {"status": "matched", "sha256": sha256(OUTPUT.read_bytes()).hexdigest()}
    except ERRORS as exc:
        report["compiled_bundle"] = {"status": "unverified", "reason": str(exc)}
    report["passed"] &= (report["compiled_bundle"]["status"] == "matched"
                         and all(check["status"] == "passed" for check in reviewed.values()))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = bundled_report()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for name, case in report["cases"].items():
        print(name, case["status"], case.get("analysis") or case["reason"])
    print(f"{report['counts'].get('passed', 0)}/{report['total']} automatic exports passed")
    for name, check in report.get("reviewed_models", {}).items():
        print("Reviewed model", name, check["status"], check["scope"])
        print(check.get("reason", check.get("evidence", "")))
    for result in (report, report.get("compiled_bundle", {})):
        if "reason" in result:
            print(result["reason"], file=sys.stderr)
    sys.exit(0 if report["passed"] else 1)

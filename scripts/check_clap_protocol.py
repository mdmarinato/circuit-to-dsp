"""Run pinned external clap-validator on the two trusted project fixtures (Linux)."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_plugin import build

VALIDATOR_SHA256 = "d9a78bfe781719de450bc5013141496eb13e1d9a538c67de1b8d325628670dbf"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validator", type=Path, required=True)
    parser.add_argument("--dpf", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new scratch evidence directory")
    opt = parser.parse_args()
    validator, dpf, out = opt.validator.resolve(), opt.dpf.resolve(), opt.out.resolve()
    if digest(validator) != VALIDATOR_SHA256:
        parser.error("Use the pinned executable from the verified official Ubuntu x86-64 0.4.1 archive.")
    version = subprocess.check_output([validator, "--version"], text=True).strip()
    if version != "clap-validator 0.4.1":
        parser.error("Unexpected validator version.")
    out.mkdir(exist_ok=False)
    schmitt_source = ROOT / "fixtures/factory/schmitt-oscillator.cir"
    effect_source = ROOT / "fixtures/factory/feedforward-compressor.cir"
    schmitt_name = build(schmitt_source, dpf, out / "schmitt", schmitt=True)
    effect_name = build(effect_source, dpf, out / "compressor", compressor=True)
    schmitt = out / "schmitt" / (schmitt_name + ".clap")
    compressor = out / "compressor" / (effect_name + ".clap")
    probe, negative = out / "parameter-count", out / "invalid-metadata.clap"
    cxx = os.environ.get("CXX", "c++")
    flags = ["-std=c++17", "-Wall", "-Wextra", "-Werror", "-I"+str(dpf)]
    subprocess.run([cxx, *flags, ROOT/"tests/fixtures/clap_parameter_count.cpp", "-ldl", "-o", probe],
                   check=True, timeout=90)
    subprocess.run([cxx, *flags, "-shared", "-fPIC", ROOT/"tests/fixtures/clap_invalid_descriptor.cpp",
                    "-o", negative], check=True, timeout=90)
    parameters = {
        "schmitt": int(subprocess.check_output([probe, schmitt, "0"], timeout=30)),
        "compressor": int(subprocess.check_output([probe, compressor, "3"], timeout=30)),
    }
    # Keep the official validator's subprocess isolation and full reports.
    # Scratch HOME avoids leaving an implicit test cache in the caller's home.
    scratch_home = out / "validator-home"
    scratch_home.mkdir()
    env = {**os.environ, "HOME": str(scratch_home), "XDG_CONFIG_HOME": str(scratch_home / "config"),
           "XDG_CACHE_HOME": str(scratch_home / "cache")}

    def validate(label, paths, extra=(), metadata_negative=False):
        p = subprocess.run([validator, "validate", "--json", "--hide-output", "--jobs", "2",
                            *extra, *paths], env=env, capture_output=True, timeout=180)
        stdout, stderr = out / f"{label}.json", out / f"{label}.stderr"
        stdout.write_bytes(p.stdout)
        stderr.write_bytes(p.stderr)
        result = {"exit": p.returncode, "stdout_sha256": digest(stdout), "stderr_sha256": digest(stderr)}
        if metadata_negative:
            result["expected_empty_id_rejected"] = (p.returncode != 0 and
                b"'id' field: The string is empty" in p.stderr)
        else:
            rows = json.loads(p.stdout)["results"]
            result["counts"] = dict(Counter(row["status"]["code"] for row in rows))
            result["not_success"] = [
                {"test": test["test"], "artifact": Path(test["path"]).name, **row["status"]}
                for row in rows if row["status"]["code"] != "success"
                for test in row["test"].values()
            ]
        return result

    full = validate("unfiltered", [schmitt, compressor])
    # Diagnostic only: omit exactly the test with the tagged validator's
    # zero-divisor bug, constrained to the ABI-proven zero-parameter bundle.
    diagnostic = validate("schmitt-diagnostic", [schmitt], ["--exclude", "^param-conversions$"])
    invalid = validate("invalid-metadata", [negative], metadata_negative=True)
    record = {
        "scope": "CLAP protocol only; not output fidelity, DAW, physical, or release qualification",
        "git_head": subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"], text=True).strip(),
        "git_tree": subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD^{tree}"],
                                            text=True).strip(),
        "validator_sha256": digest(validator),
        "validator_version": version,
        "fixture_sha256": {"schmitt": digest(schmitt_source), "compressor": digest(effect_source)},
        "bundles_sha256": {"schmitt": digest(schmitt), "compressor": digest(compressor)},
        "parameter_counts": parameters,
        "unfiltered": full,
        "schmitt_diagnostic_only": diagnostic,
        "invalid_metadata": invalid,
    }
    (out / "receipt.json").write_text(json.dumps(record, indent=2)+"\n")
    print(json.dumps(record, indent=2))
    if not invalid["expected_empty_id_rejected"]:
        parser.exit(1, "The metadata negative control did not fail for the expected reason.\n")
    # A filtered pass does not override the external unfiltered exit status.
    raise SystemExit(full["exit"])


if __name__ == "__main__":
    main()

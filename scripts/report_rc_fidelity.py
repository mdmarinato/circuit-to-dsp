"""Measure the 48 kHz RC exporter against discrete theory and ngspice."""
import argparse
import cmath
import hashlib
import json
import math
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.converter import analyze_netlist
from scripts.spice_decks import ac_deck, ac_responses

FS = 48_000
SAMPLES = 8192
R = 10_000
C = 100e-9
IMPLEMENTATION_LIMITS = {"max_gain_db": 0.001, "max_phase_deg": 0.01}
CASES = {
    "low_pass": ".netlist\nR1 in out 10k\nC1 out 0 100n\n.end\n",
    "high_pass": ".netlist\nC1 in out 100n\nR1 out 0 10k\n.end\n",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def render_filter(source, stimulus):
    if shutil.which("node") is None:
        raise ValueError("Node.js is required to verify Vult. Install it and put node on PATH, then retry.")
    compiler = ROOT / "node_modules/.bin/vultc"
    if not compiler.is_file():
        raise ValueError("Vult compiler not installed. Run npm ci in the Circuit2DSP checkout, then retry.")
    with tempfile.TemporaryDirectory() as tmp:
        vult = Path(tmp) / "Circuit.vult"
        vult.write_text(source)
        js = subprocess.check_output([compiler, "-jscode", vult], timeout=30)
    samples = subprocess.check_output(["node", "-e", """
const {kernel, input} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const engine = {abs:Math.abs, exp:Math.exp};
new Function(kernel).call(engine);
const filter = engine.Circuit_filter_sample_init
    ? engine.Circuit_filter_sample.bind(engine, engine.Circuit_filter_sample_init())
    : engine.Circuit_filter_sample.bind(engine);
console.log(JSON.stringify(input.map(value => filter(value, 1))));
"""], input=json.dumps({"kernel": js.decode(), "input": list(stimulus)}).encode(), timeout=15)
    values = np.asarray(json.loads(samples), dtype=float)
    if values.shape != (len(stimulus),) or not np.isfinite(values).all():
        raise ValueError("Invalid compiled response.")
    return values, digest(js)


def impulse(source):
    stimulus = np.zeros(SAMPLES)
    stimulus[0] = 1
    values, compiler_hash = render_filter(source, stimulus)
    if abs(values[-1]) > 1e-12:
        raise ValueError("Vult impulse is invalid or still has a measurable tail.")
    return values, compiler_hash


def continuous(kind, frequencies):
    s_rc = 2j * np.pi * frequencies * R * C
    return (1 if kind == "low_pass" else s_rc) / (1 + s_rc)


def errors(actual, expected):
    ratio = actual / expected
    gain = 20 * np.log10(np.abs(ratio))
    phase = np.angle(ratio, deg=True)
    return {
        "max_gain_db": float(np.max(np.abs(gain))),
        "rms_gain_db": float(np.sqrt(np.mean(gain ** 2))),
        "max_phase_deg": float(np.max(np.abs(phase))),
        "rms_phase_deg": float(np.sqrt(np.mean(phase ** 2))),
    }


def within_implementation_limits(metrics):
    return all(metrics[key] <= limit for key, limit in IMPLEMENTATION_LIMITS.items())


def gain_phase(values):
    return [[round(20 * math.log10(abs(v)), 9), round(math.degrees(cmath.phase(v)), 9)] for v in values]


def ngspice_package_version():
    if not shutil.which("dpkg-query"):
        return None
    result = subprocess.run(["dpkg-query", "-W", "-f=${Version}", "libngspice0"],
                            capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def measure():
    cutoff = 1 / (2 * np.pi * R * C)
    frequencies = np.unique(np.r_[np.geomspace(20, 0.45 * FS, 200), cutoff / 10, cutoff, 10 * cutoff, FS / 10])
    warped = FS / np.pi * np.tan(np.pi * frequencies / FS)
    basis = np.exp(-2j * np.pi * frequencies[:, None] * np.arange(SAMPLES) / FS)
    spice = ac_responses(CASES, np.concatenate((frequencies, warped)))
    cases = {}
    for kind, netlist in CASES.items():
        source = analyze_netlist(netlist.encode())["source"]
        samples, compiler_hash = impulse(source)
        measured = basis @ samples
        nominal = continuous(kind, frequencies)
        discrete = continuous(kind, warped)
        spice_nominal, spice_warped = np.split(np.asarray(spice[kind]), 2)
        # Change the model alone so the unchanged circuit reference can detect it.
        mutated = analyze_netlist(netlist.replace("10k", "10.1k").encode())["source"]
        mutated_samples, _ = impulse(mutated)
        implementation = errors(measured, discrete)
        mutation = errors(basis @ mutated_samples, discrete)
        cases[kind] = {
            "implementation_passed": within_implementation_limits(implementation),
            "resistance_mutation_detected": not within_implementation_limits(mutation),
            "netlist": netlist,
            "netlist_sha256": digest(netlist.encode()),
            "spice_deck_sha256": digest(ac_deck(netlist).encode()),
            "vult_sha256": digest(source.encode()),
            "compiled_js_sha256": compiler_hash,
            "gain_db_phase_deg": {
                "vult": gain_phase(measured),
                "analytical_discrete": gain_phase(discrete),
                "analytical_continuous": gain_phase(nominal),
                "ngspice_nominal": gain_phase(spice_nominal),
                "ngspice_mapped": gain_phase(spice_warped),
            },
            "errors": {
                "ngspice_vs_continuous": errors(spice_nominal, nominal),
                "implementation": implementation,
                "discretization": errors(discrete, nominal),
                "vult_vs_ngspice_mapped": errors(measured, spice_warped),
                "resistance_mutation": mutation,
            },
        }
    return {
        "sample_rate_hz": FS,
        "impulse_samples": SAMPLES,
        "implementation_limits": IMPLEMENTATION_LIMITS,
        "resistance_ohm": R,
        "capacitance_f": C,
        "method": "Bilinear without cutoff prewarping. Mapped SPICE frequencies use fs/pi * tan(pi*f/fs).",
        "phase_convention": "Degrees using exp(-j*omega*n). Error uses the principal angle of the response ratio.",
        "nominal_hz": frequencies.tolist(),
        "mapped_hz": warped.tolist(),
        "tools": {
            "python": platform.python_version(),
            "ngspice_debian_package": ngspice_package_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "node": subprocess.check_output(["node", "--version"], text=True).strip(),
            "vult": json.loads((ROOT / "node_modules/vult/package.json").read_text())["version"],
        },
        "cases": cases,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "build/rc-fidelity.json")
    args = parser.parse_args()
    report = measure()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")
    for kind, case in report["cases"].items():
        print(kind, json.dumps(case["errors"], sort_keys=True))

    for kind, case in report["cases"].items():
        if not case["implementation_passed"]:
            raise SystemExit(f"{kind}: Vult disagrees with the discrete analytical reference.")
        if not case["resistance_mutation_detected"]:
            raise SystemExit(f"{kind}: the comparison missed the 1% resistance mutation.")

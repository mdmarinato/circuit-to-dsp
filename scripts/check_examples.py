"""Measure component coverage and Vult code generation on the bundled PDFs."""

import json
from hashlib import sha256
from math import pi
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.converter import analyze
from circuit2vult.vultgen import BehavioralTemplates


def run(*args):
    return subprocess.check_output(args, text=True)


def check_rc(work):
    original = (ROOT / "examples/vector_rc.pdf").read_bytes()
    pdf = work / "rc.pdf"
    vult = work / "Circuit.vult"
    cases = (
        (10_000, 100e-9, None),
        (20_000, 100e-9, (b"<31306b>", b"<32306b>")),
        (10_000, 200e-9, (b"<3130306e>", b"<3230306e>")),
    )
    for resistance, capacitance, edit in cases:
        if edit:
            old, new = edit
            if original.count(old) != 1 or len(old) != len(new):
                raise ValueError("The RC fixture's PDF text encoding changed")
            pdf.write_bytes(original.replace(old, new))
        else:
            pdf.write_bytes(original)

        model = analyze(pdf)
        if model["kind"] != "low_pass":
            raise ValueError(f"Expected low_pass, received {model['kind']}")
        expected_evidence = (
            f"R1 IN OUT {resistance / 1000:g}K → R between in and out ({resistance:g} ohms)",
            f"C1 OUT 0 {capacitance * 1e9:g}N → C between out and 0 ({capacitance:g} F)",
        )
        for item in expected_evidence:
            if not any(item in entry for entry in model["evidence"]):
                raise ValueError(f"Missing component evidence: {item}")

        vult.write_text(model["source"])
        kernel = run(ROOT / "node_modules/.bin/vultc", "-jscode", vult)
        impulse = subprocess.check_output(
            ["node", "-e", """
const engine = {};
new Function(require('node:fs').readFileSync(0, 'utf8')).call(engine);
const state = engine.Circuit_filter_sample_init();
console.log(JSON.stringify([1, 0, 0].map(x => engine.Circuit_filter_sample(state, x, 1))));
"""],
            input=kernel,
            text=True,
        )
        samples = json.loads(impulse)
        k = 2 * 48_000 * resistance * capacitance
        gain = 1 / (1 + k)
        pole = (k - 1) / (k + 1)
        expected = [gain, gain * (1 + pole), gain * (1 + pole) * pole]
        if len(samples) != len(expected) or not all(
            abs(actual - target) < 1e-8 for actual, target in zip(samples, expected)
        ):
            raise ValueError(f"Compiled impulse {samples} differs from {expected}")
        cutoff = 1 / (2 * pi * resistance * capacitance)
        digest = sha256(model["source"].encode()).hexdigest()[:12]
        print(f"RC: {resistance:g} Ω, {capacitance * 1e9:g} nF, {cutoff:.4f} Hz, "
              f"Vult SHA-256 {digest}, impulse[0] {samples[0]:.10f}")


def read_report(work, name, key):
    return json.loads((work / name).read_text())[key]


def check_reference(work):
    run(sys.executable, ROOT / "circuit2vult/circuit2vult.py",
        ROOT / "examples/monotron_DELAY_sch.pdf", "--out", work, "--end", "vultgen")
    report = json.loads((work / "components.json").read_text())
    components = report["componentes"]
    inspected = report["instrument_values"]
    nets = read_report(work, "nets.json", "redes")
    by_name = {component["designador"]: component for component in components}
    for name, expected in (("C43", 100e-6), ("C44", 330e-6), ("R64", 470.0)):
        if abs(by_name[name]["valor_normalizado"] - expected) > 1e-12:
            raise ValueError(f"Wrong output component value at {name}.")
    pin_counts = {}
    for net in nets:
        for pin in net["pinos"]:
            name = pin["designador"]
            pin_counts.setdefault(name, set()).add(pin["pin_nome"])
    print(f"Korg: {len(components)} candidates, "
          f"{sum(bool(component['valor']) for component in components)} with value text, "
          f"{len(pin_counts.keys() & by_name.keys())} with at least one connected pin")
    for name in ("R71", "C21", "R73", "R51", "C19"):
        component = by_name.get(name)
        value = component["valor"] if component else "missing candidate"
        print(f"  {name}: {value}, {len(pin_counts.get(name, ()))} connected pins")

    original = (work / "vultgen/monotron_delay.vult").read_text()
    modified = work / "components-modified.json"
    regenerated = work / "modified-vult"
    # Hold the block assignment and net graph fixed to isolate each value.
    for name, label, value in (
        ("R71", "9.4K", 9400.0), ("C21", "6600p", 6.6e-9),
        ("C23", "68n", 68e-9), ("C28", "56n", 56e-9), ("R67", "12K", 12000.0),
        ("C18", "0.02u", 2e-8), ("C19", "6800p", 6.8e-9), ("R82", "22K", 22000.0),
    ):
        changed_components = [
            dict(component, valor=label, valor_normalizado=value)
            if component["designador"] == name else component
            for component in components
        ]
        # A text edit alone must fail when both extraction passes saw the
        # component. Some labels (including C19) exist only in vector inspection.
        if name in by_name:
            try:
                BehavioralTemplates.monotron_delay_complete(changed_components, inspected)
            except ValueError as exc:
                if str(exc) != f"Conflicting instrument value for {name}.":
                    raise
            else:
                raise ValueError(f"Accepted conflicting readings for {name}.")
        modified.write_text(json.dumps({
            **report, "componentes": changed_components,
            "instrument_values": {**inspected, name: value},
        }))
        run(sys.executable, ROOT / "circuit2vult/vultgen/generator.py", work / "blocks.json",
            modified, work / "nets.json", "--out-dir", regenerated)
        changed = (regenerated / "monotron_delay.vult").read_text()
        before = f"val {name.lower()} = {inspected[name]:.10e};"
        after = f"val {name.lower()} = {value:.10e};"
        if original.count(before) != 1 or changed != original.replace(before, after):
            raise ValueError(f"Expected exactly one updated Vult parameter for {name}.")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="circuit-examples-") as temporary:
        directory = Path(temporary)
        check_rc(directory)
        check_reference(directory / "reference")

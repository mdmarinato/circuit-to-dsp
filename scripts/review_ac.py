"""Check reviewed passive AC networks against ngspice before releasing a Vult model."""

import argparse
from copy import deepcopy
from decimal import Decimal
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.converter import analyze_netlist
from circuit2dsp.inspection import inspect_drawing
from scripts.review_dc import reconstruct, template
from scripts.report_rc_fidelity import FS, impulse
from scripts.spice_decks import ac_responses


def ac_template(report):
    review = template(report)
    review.update(output=None, frequency_hz=None, phase_deg=None, confirmed=False)
    return review


def passive_network(report, review):
    """Normalize one grounded voltage source to a unit input, retaining its phasor."""
    if review.get("confirmed") is not True:
        raise ValueError("Confirm all device values, terminals and ports first.")
    hz, phase = review["frequency_hz"], review["phase_deg"]
    if type(hz) not in (float, int) or not 1 <= hz <= 20000:
        raise ValueError("Specify the reference frequency in Hz (1 to 20000).")
    if type(phase) not in (float, int) or not -180 <= phase <= 180:
        raise ValueError("Specify a source phase in degrees (-180 to 180).")
    packet = deepcopy(review)
    for part in packet["parts"].values():
        if "reactance_ohm" not in part:
            continue
        x = part["reactance_ohm"]
        if (
            part["value"] is not None
            or type(x) not in (float, int)
            or not 1e-12 <= abs(x) <= 1e12
            or part["kind"] != ("capacitor" if x < 0 else "inductor")
        ):
            raise ValueError(
                "Use either SI value or signed reactance (+L, -C) at the reference frequency."
            )
        omega = 2 * math.pi * hz
        part["value"] = x / omega if x > 0 else -1 / (omega * x)
    rows = reconstruct(report, packet, ac=True)
    sources = [row for row in rows if row[0].startswith("V")]
    if len(sources) != 1 or sources[0][2] != "0":
        raise ValueError("Use one voltage source with its negative terminal at ground.")
    _, drive, _, amplitude = sources[0]
    out = review["output"]
    nodes = {node for _, a, b, _ in rows for node in (a, b)}
    if out not in nodes - {drive, "0", review["ground"]}:
        raise ValueError("Select an observed output distinct from the input and ground.")
    mapping = {drive: "in", out: "out", "0": "0"}
    for node in sorted(nodes - mapping.keys()):
        mapping[node] = f"n{len(mapping)}"
    branches = [
        (name, mapping[a], mapping[b], value) for name, a, b, value in rows if not name.startswith("V")
    ]
    if len(branches) > 32 or len(nodes) > 14:
        raise ValueError("Use at most 32 passive branches and 12 unknown nodes.")
    lines = [f"{name} {a} {b} {Decimal(str(value)):f}" for name, a, b, value in branches]
    return branches, "\n".join([".netlist", *lines, ".end", ""]), amplitude


def solve(branches, hz):
    """Independent complex nodal solution at a physical frequency with VIN = 1."""
    known = {"in": 1, "0": 0}
    nodes = sorted({n for _, a, b, _ in branches for n in (a, b)} - known.keys())
    matrix = np.zeros((len(nodes), len(nodes)), complex)
    rhs = np.zeros(len(nodes), complex)
    s = 2j * np.pi * hz
    for name, a, b, value in branches:
        y = {"R": 1 / value, "L": 1 / (s * value), "C": s * value}[name[0]]
        for node, other in ((a, b), (b, a)):
            if node in known:
                continue
            i = nodes.index(node)
            matrix[i, i] += y
            if other in known:
                rhs[i] += y * known[other]
            else:
                matrix[i, nodes.index(other)] -= y
    if np.linalg.cond(matrix) > 1e10:
        raise ValueError("Ill-conditioned AC network.")
    return np.linalg.solve(matrix, rhs)[nodes.index("out")]


def validate(report, review):
    branches, netlist, amplitude = passive_network(report, review)
    hz = review["frequency_hz"]
    frequencies = sorted({20, 100, 500, 1000, 5000, 10000, 20000, hz})
    theory = np.array([solve(branches, f) for f in frequencies])
    reference = np.array(ac_responses({"review": netlist}, frequencies)["review"])
    if not np.isfinite(reference).all() or not np.allclose(theory, reference, rtol=1e-6, atol=1e-8):
        raise ValueError("Nodal and ngspice phasors disagree. Export blocked.")
    model = analyze_netlist(netlist.encode())
    samples, compiler_hash = impulse(model["source"])
    digital = FS / np.pi * np.arctan(np.pi * np.asarray(frequencies) / FS)
    measured = np.exp((-2j * np.pi / FS) * digital[:, None] * np.arange(len(samples))) @ samples
    if not np.allclose(measured, reference, rtol=1e-5, atol=1e-7):
        raise ValueError("Compiled Vult disagrees with mapped ngspice responses. Export blocked.")
    out = amplitude * np.exp(1j * np.radians(review["phase_deg"])) * reference[frequencies.index(hz)]
    evidence = dict(
        sha256=report["sha256"],
        page=report["page"],
        netlist=netlist,
        sample_rate_hz=FS,
        frequency_hz=hz,
        source_volts=amplitude,
        phase_deg=review["phase_deg"],
        output_net=review["output"],
        output_volts=[out.real, out.imag],
        compiler_output_sha256=compiler_hash,
        analog_hz=frequencies,
        digital_hz=digital.tolist(),
        max_nodal_error=float(max(abs(theory - reference))),
        max_vult_error=float(max(abs(measured - reference))),
    )
    return evidence, model["source"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("review", type=Path, nargs="?")
    parser.add_argument("--page", type=int, default=1)
    parser.add_argument("--vult", type=Path, help="Create a new file only after both comparisons pass.")
    parser.add_argument(
        "--json-errors", action="store_true", help="Return review errors as JSON for Studio."
    )
    args = parser.parse_args()
    try:
        packet = json.loads(args.review.read_text()) if args.review else None
        report = inspect_drawing(
            args.drawing.read_bytes(), packet["page"] if args.review else args.page
        )
        if args.review:
            evidence, source = validate(report, packet)
            if args.vult:
                with args.vult.open("x") as destination:
                    destination.write(source)
            else:
                evidence["vult"] = source
        elif args.vult:
            parser.error("Supply a confirmed review for Vult export.")
        else:
            evidence = ac_template(report)
        print(json.dumps(evidence, indent=2, allow_nan=False))
    except (
        KeyError,
        TypeError,
        ValueError,
        OSError,
        AttributeError,
        RuntimeError,
        subprocess.SubprocessError,
        np.linalg.LinAlgError,
    ) as exc:
        if args.json_errors:
            if isinstance(exc, (ValueError, KeyError, TypeError, AttributeError)):
                reason = str(exc) if isinstance(exc, ValueError) else "Supply a complete AC review."
                print(json.dumps({"error": reason}))
                sys.exit(2)
            sys.exit(1)
        parser.error(str(exc))

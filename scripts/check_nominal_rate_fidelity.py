"""Preregistered internal-rate diagnostic, not a resampled/export product."""
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import subprocess

import numpy as np

from scripts.report_rc_fidelity import (
    IMPLEMENTATION_LIMITS, errors, render_filter, within_implementation_limits,
)
from scripts.spice_decks import ac_responses


RATES = (48000, 96000, 192000, 384000)
MODES = ("ordinary", "prewarp")
SEED = 0x5eeda123
DRAWS = 4
BAND_LIMIT = (0.5, 1.)
REFERENCE_ABS = 2e-10
REFERENCE_REL = 1e-8
IMPULSE_SAMPLES = 16384
TAIL_LIMIT = 1e-12
FAMILIES = (
    ("rc", 10000., None, 100e-9),
    ("moderate_rlc", 470., .01, 100e-9),
    ("higher_q_rlc", 47., .01, 100e-9),
)
SPOTS = (
    ("rc", "C", 48000, "ordinary"),
    ("rc", "C", 192000, "ordinary"),
    ("rc", "C", 192000, "prewarp"),
    ("rc", "R", 48000, "ordinary"),
    ("rc", "R", 192000, "ordinary"),
    ("moderate_rlc", "C", 48000, "ordinary"),
    ("moderate_rlc", "C", 192000, "ordinary"),
    ("moderate_rlc", "C", 192000, "prewarp"),
    ("higher_q_rlc", "R", 48000, "ordinary"),
    ("higher_q_rlc", "R", 192000, "ordinary"),
    ("higher_q_rlc", "R", 384000, "ordinary"),
    ("higher_q_rlc", "L", 192000, "prewarp"),
)


@dataclass(frozen=True)
class Network:
    family: str
    draw: int
    resistance: float
    inductance: float | None
    capacitance: float
    tolerance_bps: tuple

    @property
    def name(self):
        return f"{self.family}:{self.draw}"

    @property
    def outputs(self):
        return ("C", "R") if self.inductance is None else ("C", "R", "L")

    @property
    def anchor(self):
        return (1. / (2 * math.pi * self.resistance * self.capacitance)
                if self.inductance is None else
                1. / (2 * math.pi * math.sqrt(self.inductance * self.capacitance)))


def population():
    state = SEED
    rows = []
    for family, r, l, c in FAMILIES:
        rows.append(Network(family, 0, r, l, c, (0, None if l is None else 0, 0)))
        for draw in range(1, DRAWS + 1):
            bp = []
            values = []
            for value, span in ((r, 500), (l, 1000), (c, 1000)):
                if value is None:
                    bp.append(None)
                    values.append(None)
                    continue
                state = (1664525 * state + 1013904223) & 0xffffffff
                delta = state % (2 * span + 1) - span
                bp.append(delta)
                values.append(value * (10000 + delta) / 10000)
            rows.append(Network(family, draw, *values, tuple(bp)))
    return rows


def deck(case):
    literal = lambda value: format(value, ".17g")
    if case.inductance is None:
        lines = [f"R1 in out {literal(case.resistance)}"]
    else:
        lines = [f"R1 in a {literal(case.resistance)}",
                 f"L1 a out {literal(case.inductance)}"]
    return "\n".join([".netlist", *lines, f"C1 out 0 {literal(case.capacitance)}", ".end"])


def frequency_grid(case):
    anchor = [case.anchor * scale for scale in (.98, 1., 1.02)]
    return np.unique(np.r_[np.geomspace(20., 20000., 41),
                           [100., 1000., 5000., 10000., 15000., 20000., 21600.],
                           [f for f in anchor if 20. <= f <= 21600.]])


def mapping_k(case, rate, mode):
    if rate not in RATES or mode not in MODES:
        raise ValueError("Unknown preregistered mapping.")
    if mode == "ordinary":
        return 2. * rate
    return 2 * math.pi * case.anchor / math.tan(math.pi * case.anchor / rate)


def mapped_frequencies(case, frequencies, rate, mode):
    frequencies = np.asarray(frequencies, dtype=float)
    if frequencies.ndim != 1 or not np.isfinite(frequencies).all() or not np.all(
            (frequencies > 0) & (frequencies < rate / 2)):
        raise ValueError("Nominal frequencies must be positive and below internal Nyquist.")
    return mapping_k(case, rate, mode) * np.tan(np.pi * frequencies / rate) / (2 * np.pi)


def analog(case, frequencies):
    """Independent complex series impedance divider."""
    s = 2j * np.pi * np.asarray(frequencies, dtype=float)
    zc = 1. / (s * case.capacitance)
    zr = case.resistance
    zl = 0. if case.inductance is None else s * case.inductance
    total = zr + zl + zc
    result = {"C": zc / total, "R": zr / total}
    if case.inductance is not None:
        result["L"] = zl / total
    return result


def coefficients(case, output, rate, mode):
    """Independent polynomial substitution, not product source synthesis."""
    k = mapping_k(case, rate, mode)
    p = case.resistance * case.capacitance * k
    if case.inductance is None:
        d = np.array([1. + p, 1. - p])
        b = {"C": np.array([1., 1.]), "R": np.array([p, -p])}[output]
    else:
        q = case.inductance * case.capacitance * k * k
        d = np.array([1. + p + q, 2. - 2. * q, 1. - p + q])
        b = {"C": np.array([1., 2., 1.]), "R": np.array([p, 0., -p]),
             "L": np.array([q, -2. * q, q])}[output]
    return b / d[0], d / d[0]


def discrete(case, output, frequencies, rate, mode):
    b, a = coefficients(case, output, rate, mode)
    z = np.exp(-2j * np.pi * frequencies / rate)
    return np.polynomial.polynomial.polyval(z, b) / np.polynomial.polynomial.polyval(z, a)


def comparison_ratio(got, expected):
    if (np.shape(got) != np.shape(expected) or not np.isfinite(got).all()
            or not np.isfinite(expected).all()):
        raise ValueError("Incomplete or nonfinite reference comparison.")
    return float(np.max(abs(got - expected) / (REFERENCE_ABS + REFERENCE_REL * abs(expected))))


def drop_probes(case, response):
    response = np.asarray(response, dtype=complex)
    length = 2 if case.inductance is None else 3
    if response.ndim != 2 or response.shape[1] != length:
        raise ValueError("Incomplete ngspice reference probes.")
    vin = response[:, 0]
    if not np.allclose(vin, 1., atol=1e-12, rtol=0):
        raise ValueError("Unity source mismatch.")
    out = response[:, -1]
    if case.inductance is None:
        return {"C": out, "R": vin - out}
    return {"C": out, "R": vin - response[:, 1], "L": response[:, 1] - out}


def nominal_metrics(frequencies, got, expected):
    ratio = got / expected
    if not np.isfinite(ratio).all() or np.any(ratio == 0):
        raise ValueError("Invalid gain/phase ratio.")
    gain = 20. * np.log10(abs(ratio))
    phase = np.angle(ratio, deg=True)
    band = np.flatnonzero(frequencies <= 20000.)
    edge, = np.flatnonzero(frequencies == 21600.)
    gi = band[np.argmax(abs(gain[band]))]
    pi = band[np.argmax(abs(phase[band]))]
    return {"max_gain_db": float(abs(gain[gi])), "gain_worst_hz": float(frequencies[gi]),
            "max_phase_deg": float(abs(phase[pi])), "phase_worst_hz": float(frequencies[pi]),
            "edge_gain_db": float(gain[edge]), "edge_phase_deg": float(phase[edge])}


def evaluate_network(case):
    frequencies = frequency_grid(case)
    groups = [(rate, mode, mapped_frequencies(case, frequencies, rate, mode))
              for rate in RATES for mode in MODES]
    all_frequencies = np.concatenate([frequencies, *(g[2] for g in groups)])
    probes = ("in", "out") if case.inductance is None else ("in", "a", "out")
    raw = ac_responses({case.name: deck(case)}, all_frequencies, probes=probes)[case.name]
    physical = drop_probes(case, raw)
    independent = analog(case, all_frequencies)
    size = len(frequencies)
    rows = {}
    for output in case.outputs:
        reference = physical[output][:size]
        reference_ratio = comparison_ratio(reference, independent[output][:size])
        modes = {}
        for index, (rate, mode, mapped) in enumerate(groups, 1):
            segment = slice(index * size, (index + 1) * size)
            try:
                measured = physical[output][segment]
                analog_ratio = comparison_ratio(measured, independent[output][segment])
                candidate = discrete(case, output, frequencies, rate, mode)
                discrete_ratio = comparison_ratio(candidate, measured)
                _, a = coefficients(case, output, rate, mode)
                pole = float(np.max(abs(np.roots(a))))
                metrics = nominal_metrics(frequencies, candidate, reference)
                complete = (pole < 1. and max(reference_ratio, analog_ratio, discrete_ratio) <= 1.)
                meets = bool(complete and metrics["max_gain_db"] <= BAND_LIMIT[0]
                             and metrics["max_phase_deg"] <= BAND_LIMIT[1])
                row = {"status": "measured" if complete else "incomplete", "rate": rate,
                       "mode": mode, "k": mapping_k(case, rate, mode), "pole_max": pole,
                       "mapped_reference_ratio": analog_ratio, "discrete_reference_ratio": discrete_ratio,
                       "metrics": metrics, "meets_diagnostic_target": meets}
            except (ValueError, np.linalg.LinAlgError, FloatingPointError) as exc:
                row = {"status": "blocked", "rate": rate, "mode": mode,
                       "reason": str(exc), "meets_diagnostic_target": False}
            modes.setdefault(mode, []).append(row)
        minimum = {mode: next((r["rate"] for r in entries if r["meets_diagnostic_target"]), None)
                   for mode, entries in modes.items()}
        rows[output] = {"status": "measured" if all(r["status"] == "measured"
                                                  for entries in modes.values() for r in entries) else "incomplete",
                        "nominal_reference_ratio": reference_ratio, "minimum_rate": minimum, "mappings": modes}
    return {"name": case.name, "family": case.family, "draw": case.draw,
            "values": [case.resistance, case.inductance, case.capacitance],
            "tolerance_bps": list(case.tolerance_bps),
            "input_sha256": sha256(deck(case).encode()).hexdigest(),
            "anchor_hz": case.anchor, "frequency_hz": frequencies.tolist(),
            "status": "measured" if all(r["status"] == "measured" for r in rows.values()) else "incomplete",
            "outputs": rows}


def diagnostic_source(case, output, rate, mode):
    b, a = coefficients(case, output, rate, mode)
    coefficient = lambda v: f"({v:.16e})"
    terms = [f"// Research-only {case.name} {output} {rate} Hz {mode}",
             "fun filter_sample(x:real, setting:real) : real {",
             "  mem state_1;"]
    if len(a) == 3:
        terms.append("  mem state_2;")
    terms.append(f"  val y = {coefficient(b[0])} * x + state_1;")
    tail = " + state_2" if len(a) == 3 else ""
    terms.append(f"  val next_1 = {coefficient(b[1])} * x - {coefficient(a[1])} * y{tail};")
    if len(a) == 3:
        terms.append(f"  val next_2 = {coefficient(b[2])} * x - {coefficient(a[2])} * y;")
    terms.append("  state_1 = next_1;")
    if len(a) == 3:
        terms.append("  state_2 = next_2;")
    terms.extend(("  return y;", "}", "fun process(x:real) : real { return filter_sample(x, 1.0); }",
                  "fun noteOn(note:int, velocity:int, channel:int) {}",
                  "fun noteOff(note:int, channel:int) {}",
                  "fun controlChange(control:int, value:int, channel:int) {}"))
    return "\n".join(terms) + "\n"


def compiled_spot(case, output, rate, mode):
    source = diagnostic_source(case, output, rate, mode)
    stimulus = np.zeros(IMPULSE_SAMPLES)
    stimulus[0] = 1.
    trace, compiler_hash = render_filter(source, stimulus)
    frequency = frequency_grid(case)
    expected = discrete(case, output, frequency, rate, mode)
    basis = np.exp(-2j * np.pi * frequency[:, None] * np.arange(IMPULSE_SAMPLES) / rate)
    measured = basis @ trace
    tail = float(np.max(abs(trace[-256:])))
    e = errors(measured, expected)
    okay = tail <= TAIL_LIMIT and within_implementation_limits(e)
    return {"status": "measured" if okay else "incomplete",
            "source_sha256": sha256(source.encode()).hexdigest(), "compiler_sha256": compiler_hash,
            "trace_sha256": sha256(trace.astype("<f8").tobytes()).hexdigest(),
            "stimulus_sha256": sha256(stimulus.astype("<f8").tobytes()).hexdigest(),
            "tail_peak": tail, "errors": e}


def run():
    cases = population()
    rows = []
    for case in cases:
        try:
            rows.append(evaluate_network(case))
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError, np.linalg.LinAlgError) as exc:
            rows.append({"name": case.name, "family": case.family, "draw": case.draw,
                         "values": [case.resistance, case.inductance, case.capacitance],
                         "tolerance_bps": list(case.tolerance_bps),
                         "input_sha256": sha256(deck(case).encode()).hexdigest(),
                         "status": "blocked", "reason": str(exc),
                         "outputs": {output: {"status": "blocked", "reason": str(exc)}
                                     for output in case.outputs}})
    nominal = {case.family: case for case in cases if case.draw == 0}
    spots = []
    for name, output, rate, mode in SPOTS:
        row = {"family": name, "output": output, "rate": rate, "mode": mode}
        try:
            row.update(compiled_spot(nominal[name], output, rate, mode))
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError, np.linalg.LinAlgError) as exc:
            row.update(status="blocked", reason=str(exc))
        spots.append(row)
    complete = all(row["status"] == "measured" for row in (*rows, *spots))
    return {"scope": "internal-rate reference and compiled JS spot checks, no resampling/product change",
            "status": "measured" if complete else "incomplete", "network_population": len(rows),
            "observation_population": sum(len(row["outputs"]) for row in rows), "seed": hex(SEED),
            "rates": list(RATES), "modes": list(MODES), "band_hz": [20., 20000.],
            "edge_hz": 21600., "nominal_target": {"gain_db": BAND_LIMIT[0], "phase_deg": BAND_LIMIT[1]},
            "reference_allowance": {"absolute": REFERENCE_ABS, "relative": REFERENCE_REL},
            "compiled_limits": IMPLEMENTATION_LIMITS, "impulse_samples": IMPULSE_SAMPLES,
            "tail_limit": TAIL_LIMIT, "networks": rows, "compiled_spots": spots}


def main():
    result = run()
    print(json.dumps(result, indent=2, allow_nan=False))
    raise SystemExit(0 if result["status"] == "measured" else 1)


if __name__ == "__main__":
    main()

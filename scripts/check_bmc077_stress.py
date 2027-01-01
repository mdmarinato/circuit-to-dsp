"""Conditional DAC sensitivity. Resistances and drops below are imposed stimuli."""
import itertools
import math

from scripts.check_bmc077_devices import classify
from scripts.check_bmc077_ladder_codes import bits


def pin(jack, drop, source):
    if not all(map(math.isfinite, (jack, drop, source))) or min(drop, source) < 0:
        raise ValueError("Invalid imposed drive")
    return max(0., jack - drop) * 100000 / (100000 + source)


def possibilities(inputs, supply):
    if len(inputs) != 6:
        raise ValueError("Expected six pins in MSB order")
    known = [classify(v, supply) for v in inputs]
    return [word for word in range(64)
            if all(a is None or a == b for a, b in zip(known, bits(word), strict=True))]


def input_sweep():
    rows = []
    for jack, drop, source in itertools.product((-5, 0, 1.5, 3.5, 5, 10), (0, .7), (0, 10000, 100000)):
        v = pin(jack, drop, source)
        rows.append((jack, drop, source, v, classify(v, 5)))
    return rows


# Branches MSB first, then five horizontal links, then the shunt at bit six.
NOMINAL = (200000.,)*6 + (100000.,)*5 + (200000.,)


def ladder(code, resistors=NOMINAL, drive=(0., 0.), rail=5.):
    """Reduce from the LSB to the MSB. Drive is extra series ohms (low, high)."""
    if (type(code) is not int or len(resistors) != 12 or len(drive) != 2
            or any(not math.isfinite(v) or v <= 0 for v in (*resistors, rail))
            or any(not math.isfinite(v) or v < 0 for v in drive)):
        raise ValueError("Invalid ladder")
    word = bits(code)
    voltage, resistance = 0., resistors[-1]
    for i in reversed(range(6)):
        b = word[i]
        branch = resistors[i] + drive[b]
        voltage += (rail*b - voltage) * resistance / (resistance + branch)
        resistance *= branch / (resistance + branch)
        if i:
            resistance += resistors[5+i]
    return voltage, resistance


def corners(fraction):
    """Enumerate all 2^12 endpoint combinations, with ideal 0/5 V drivers."""
    import numpy as np
    if fraction not in (.001, .01, .05):
        raise ValueError("Unreviewed stress fraction")
    signs = np.array(list(itertools.product((-1, 1), repeat=12)))
    values = (1 + fraction * signs) * NOMINAL
    # Compute the six superposition weights from the six-node conductance matrix.
    g = 1 / values
    matrix = np.zeros((len(g), 6, 6))
    for i in range(6):
        matrix[:, i, i] = g[:, i]
    matrix[:, 5, 5] += g[:, -1]
    for i in range(5):
        edge = g[:, 6+i]
        matrix[:, i, i] += edge
        matrix[:, i+1, i+1] += edge
        matrix[:, i, i+1] = matrix[:, i+1, i] = -edge
    weights = np.linalg.inv(matrix)[:, 0, :] * g[:, :6]
    output = 5 * weights @ np.array([bits(i) for i in range(64)]).T
    steps = np.diff(output, axis=1)
    worst, code = np.unravel_index(steps.argmin(), steps.shape)
    return {"fraction": fraction, "corners": len(g),
            "nonmonotonic": int(np.sum(np.any(steps <= 0, axis=1))),
            "worst_start": int(code), "min_step_v": float(steps.min()),
            "worst_ohm": values[worst].tolist(),
            "max_endpoint_INL_lsb": float(abs(63*output/output[:, -1:] - np.arange(64)).max()),
            "max_endpoint_DNL_lsb": float(abs(63*steps/output[:, -1:] - 1).max())}


def spice_bank(resistors=NOMINAL, drive=(0., 0.), rail=5., stage=None):
    """One isolated .op deck with 64 disconnected copies, sharing only ground."""
    from scripts.check_bmc054_level_dc import spice
    from scripts.check_super_vcas_slider_cv import segment
    lines = ["BMC077 64 static words"]
    probes = []
    for code in range(64):
        tag = f"c{code}_"
        for i, bit in enumerate(bits(code)):
            node = f"{tag}n{i}"
            src = f"{tag}b{i}"
            lines.append(f"V{src} {src} 0 {rail*bit:.17g}")
            lines.append(f"R{src} {src} {node} {resistors[i]+drive[bit]:.17g}")
            if i:
                lines.append(f"R{node} {tag}n{i-1} {node} {resistors[5+i]:.17g}")
        lines.append(f"R{tag}t {tag}n5 0 {resistors[-1]:.17g}")
        if stage is None:
            probes.append(tag+"n0")
        else:
            trim, load = stage
            lines.extend([f"G{tag}a 0 {tag}int {tag}n0 {tag}neg 1",
                          f"R{tag}a {tag}int 0 1e9", f"E{tag}a {tag}amp 0 {tag}int 0 1",
                          f"R{tag}g {tag}neg 0 100k", segment(tag+"trim", tag+"amp", tag+"neg", trim),
                          f"R{tag}o {tag}amp {tag}out 1k"])
            if load is not None:
                lines.append(f"R{tag}l {tag}out 0 {load:.17g}")
            probes.append(tag+"out")
    return spice(lines+[".op", ".end"], tuple(probes))


def verify_ladder(resistors=NOMINAL, drive=(0., 0.)):
    from scripts.check_bmc077_ladder_codes import LIMIT
    reference = [ladder(i, resistors, drive)[0] for i in range(64)]
    actual = spice_bank(resistors, drive)
    errors = [abs(a-b) for a, b in zip(reference, actual, strict=True)]
    if not all(e <= LIMIT for e in errors):
        raise ValueError("Ladder voltage disagreement")
    return {"passed": len(actual), "limit_v": LIMIT, "peak_error_v": max(errors),
            "carry_step_v": actual[32]-actual[31], "full_code_v": actual[-1]}


# Diagnostic secants at the TI drive test points. Neither small-signal
# output resistance nor a guaranteed Thevenin model between those points.
SECANTS = (.4/.0032, (5-4.6)/.00065)


def impedance_stress():
    rows = []
    for rlo, rhi in itertools.product((0., SECANTS[0]), (0., SECANTS[1])):
        drive = (rlo, rhi)
        values = [ladder(i, drive=drive) for i in range(64)]
        rows.append({"imposed_low_high_ohm": drive, **verify_ladder(drive=drive),
                     "min_rth": min(r for _, r in values), "max_rth": max(r for _, r in values),
                     "max_untrimmed_change_v": max(abs(v-5*i/64) for i, (v, _) in enumerate(values))})
    return rows


def drive_demand():
    """Solve the passive loading at forced 0.4/4.6 V. Currents positive into ladder."""
    import numpy as np
    g = np.diag([1.5, 2.5, 2.5, 2.5, 2.5, 2.]) - np.eye(6, k=1) - np.eye(6, k=-1)
    sources = np.array([[4.6 if b else .4 for b in bits(i)] for i in range(64)])
    nodes = np.linalg.solve(g, sources.T / 2).T
    currents = (sources-nodes)/200000
    if not np.allclose(currents.sum(axis=1), nodes[:, 5]/200000, rtol=0, atol=1e-15):
        raise ValueError("Ladder current imbalance")
    return {"branches": currents.size, "max_source_A": float(currents.max()),
            "max_sink_A": float(-currents.min()),
            "exceed_min_drive": int(((currents > .00065) | (currents < -.0032)).sum()),
            "source_peak_sum_A": float(currents.clip(min=0).sum(axis=1).max())}


def loaded(rail, load, target, resistors=NOMINAL, drive=(0., 0.)):
    """Adjust on IN6 only. Preserve out-of-range targets at the nearest end stop."""
    from scripts.check_bmc077_calibration import LIMIT, TARGETS
    if rail not in (4.75, 5., 5.25) or load not in (None, 1000, 10000, 100000) or target not in TARGETS:
        raise ValueError("Outside the original calibration sweep")
    v = [ladder(i, resistors, drive, rail)[0] for i in range(64)]
    ratio = 1 if load is None else load / (1000+load)
    required = 100000*(target/(ratio*v[1])-1)
    trim = min(100000, max(0, required))
    amp = [x*(1+trim/100000) for x in v]
    actual = spice_bank(resistors, drive, rail, (trim, load))
    error = [abs(a*ratio-b) for a, b in zip(amp, actual, strict=True)]
    if not all(e <= LIMIT for e in error):
        raise ValueError("Conditioned amplifier comparison failed")
    return {"rail_v": rail, "load_ohm": load, "target_v": target, "required_ohm": required,
            "feasible": trim == required, "trim_ohm": trim, "numeric_matches": len(error),
            "peak_error_v": max(error), "lsb_v": actual[1], "full_code_v": actual[63],
            "max_target_error_v": max(abs(y-i*target) for i, y in enumerate(actual)),
            "peak_amp_output_v": max(amp), "max_amp_demand_A": max(
                a/(100000+trim)+(a/(1000+load) if load else 0) for a in amp),
            "swing_verified": False}


def calibration():
    from scripts.check_bmc077_calibration import TARGETS, plan
    rows = []
    for args in itertools.product((4.75, 5., 5.25), (None, 1000, 10000, 100000), TARGETS):
        row = loaded(*args)
        if row["feasible"] != plan(*args)[2]:
            raise ValueError("Trim decision changed")
        rows.append(row)
    return rows


def measure():
    from collections import Counter
    from scripts.check_bmc077_calibration import LIMIT
    stress = []
    for f in (.001, .01, .05):
        r = corners(f)
        r["spice"] = verify_ladder(r["worst_ohm"])
        r["retrim_with_secants"] = [loaded(5., load, 1/12, r["worst_ohm"], SECANTS)
                                    for load in (None, 1000, 10000, 100000)]
        stress.append(r)
    return {"scope": "forced static levels, imposed drops, independent resistance endpoints",
            "pin_class_counts": dict(Counter(str(row[-1]) for row in input_sweep())),
            "corners": stress, "secants": impedance_stress(), "currents": drive_demand(),
            "nominal_calibration": calibration(), "limit_v": LIMIT,
            "fitted_values_or_device_model_verified": False, "whole_circuit_DSP_qualified": False}


if __name__ == "__main__":
    import json
    print(json.dumps(measure(), indent=2, allow_nan=False))

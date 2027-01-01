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

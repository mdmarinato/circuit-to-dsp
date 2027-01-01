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

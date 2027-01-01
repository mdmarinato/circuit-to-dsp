"""Exact unloaded step bounds for the BMC077 ladder under fixed 0/5 V drive."""
from fractions import Fraction
from itertools import product

from scripts.check_bmc077_stress import NOMINAL


def weights(resistors):
    """Integer numerators and common denominator for six source weights, MSB first."""
    if len(resistors) != 12 or any(type(r) is not int or r <= 0 for r in resistors):
        raise ValueError("Supply twelve positive integer resistances in one common unit")
    # Reduce toward IN1. Resistance and all voltage weights share a denominator.
    resistance, denominator, sources = resistors[-1], 1, []
    for i in reversed(range(6)):
        branch = resistors[i]
        sources = [resistance] + [branch * n for n in sources]
        denominator = resistance + branch * denominator
        resistance *= branch
        if i:
            resistance += resistors[5+i] * denominator
    return sources, denominator


def steps(resistors):
    """At an increment, the rising source replaces all less significant bits."""
    sources, denominator = weights(resistors)
    return [5 * (n - sum(sources[i+1:])) for i, n in enumerate(sources)], denominator


def minimum(ppm):
    """Enumerate independent endpoints. Return the smallest adjacent-code step."""
    if type(ppm) is not int or not 0 < ppm < 1_000_000:
        raise ValueError("Expected an integer tolerance from 1 to 999999 ppm")
    # One tick is 0.1 ohm. No rounding of the twelve original resistor values.
    if any(r % 100_000 for r in NOMINAL):
        raise ValueError("Nominal resistance cannot be represented at this resolution")
    endpoints = [(int(r // 100_000) * (1_000_000 - ppm),
                  int(r // 100_000) * (1_000_000 + ppm)) for r in NOMINAL]
    worst = None
    failures = 0
    for resistors in product(*endpoints):
        increments, denominator = steps(resistors)
        value = min(increments)
        failures += value <= 0
        if worst is None or value * worst.denominator < denominator * worst.numerator:
            worst = Fraction(value, denominator)
            start = (1 << (5 - increments.index(value))) - 1
            witness = resistors
    return {"ppm": ppm, "nonincreasing_corners": failures, "minimum_v": str(worst),
            "start_code": start, "tenths_ohm": list(witness)}


def witness_check(row):
    """Check every voltage on the same resistor set against an independent DC deck."""
    from scripts.check_bmc077_ladder_codes import LIMIT, bits
    from scripts.check_bmc077_stress import spice_bank

    resistors = row["tenths_ohm"]
    numerators, divisor = weights(resistors)
    actual = spice_bank([r / 10 for r in resistors])
    errors = []
    for code, measured in zip(range(64), actual, strict=True):
        ideal = 5 * sum(w*b for w, b in zip(numerators, bits(code), strict=True)) / divisor
        errors.append(abs(measured - ideal))
    if not all(error <= LIMIT for error in errors):
        raise ValueError("Static witness failed the original ladder voltage limit")
    start = row["start_code"]
    step = actual[start+1] - actual[start]
    minimum_v = Fraction(row["minimum_v"])
    if minimum_v * step <= 0 or abs(step - float(minimum_v)) > LIMIT:
        raise ValueError("Carry direction or magnitude disagrees")
    return {"passed": len(errors), "limit_v": LIMIT, "carry_step_v": step,
            "peak_voltage_error_v": max(errors)}


def bracket():
    """Locate adjacent integer ppm bounds within the original 1% and 5% stresses."""
    low, high = minimum(10_000), minimum(50_000)
    if low["nonincreasing_corners"] or not high["nonincreasing_corners"]:
        raise ValueError("Original stresses no longer bracket a reversal")
    while high["ppm"] - low["ppm"] > 1:
        middle = minimum((low["ppm"] + high["ppm"]) // 2)
        if middle["nonincreasing_corners"]:
            high = middle
        else:
            low = middle
    return low, high


if __name__ == "__main__":
    import json
    print(json.dumps([row | {"ngspice": witness_check(row)} for row in bracket()],
                     allow_nan=False, indent=2))

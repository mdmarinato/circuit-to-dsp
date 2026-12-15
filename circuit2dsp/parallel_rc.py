"""Export a loaded parallel resistor and series RC branch."""
import math


def parallel_rc_source(graph):
    parts = {}
    for part in graph["components"]:
        nodes = frozenset(pin["node"] for pin in part["pins"])
        key = part["kind"], nodes
        if key in parts:
            return None
        parts[key] = part["value"]

    inner = set(graph["nodes"]) - {"in", "out", "0"}
    if len(inner) != 1:
        return None
    stage, = inner
    keys = (
        ("r", frozenset(("in", stage))),
        ("c", frozenset((stage, "out"))),
        ("r", frozenset(("in", "out"))),
        ("r", frozenset(("out", "0"))),
    )
    if parts.keys() != set(keys):
        return None

    series, capacitance, parallel, load = (parts[key] for key in keys)
    # H(s) = Ybranch / (Ybranch + Yload), Ybranch = 1/Rparallel + sC/(1+sRC).
    gp, gl = 1 / parallel, 1 / load
    charge = 96_000 * capacitance
    numerator = charge * (1 + gp * series)
    denominator = charge * (1 + (gp + gl) * series)
    norm = gp + gl + denominator
    b0, b1, pole = (gp + numerator) / norm, (gp - numerator) / norm, (denominator - gp - gl) / norm
    if not all(map(math.isfinite, (b0, b1, pole))) or abs(pole) >= 1:
        raise ValueError("Parallel RC values exceed the supported numerical range.")

    return f"""// Loaded parallel RC branch, bilinear transform at 48000 Hz.
fun filter_sample(x:real, setting:real) : real {{
  mem prev_x;
  mem prev_y;
  val y = ({b0:.16e}) * x + ({b1:.16e}) * prev_x + ({pole:.16e}) * prev_y;
  prev_x = x;
  prev_y = y;
  return y;
}}
fun process(x:real) : real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""

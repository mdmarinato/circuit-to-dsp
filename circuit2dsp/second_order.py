"""Graph-based Vult export for fixed second-order circuits."""

import math
from decimal import Decimal
from fractions import Fraction
import struct


# Vult 0.4.15 emits decimal coefficients with "%.12g"; JavaScript reads
# them as binary64 and native Vult emits C/C++ float literals.
_VULT_DIGITS = 12


class SecondOrderPrecisionError(ValueError):
    """A recognized biquad cannot be safely exported to both targets."""


def _binary32(value):
    return struct.unpack(">f", struct.pack(">f", value))[0]


def _target_bounds(value):
    # The source's 17 significant decimal digits round-trip its binary64
    # value. Enclose Vult's shorter decimal by a full last-place decimal
    # unit (conservative vs half-unit rounding), then enclose parsing on
    # both targets. Widen binary64 endpoints before rounding to binary32.
    if value == 0.0:
        return Fraction(0), Fraction(0)
    exponent = Decimal.from_float(value).adjusted() - _VULT_DIGITS + 1
    unit = 10.0 ** exponent
    low = math.nextafter(value - unit, -math.inf)
    high = math.nextafter(value + unit, math.inf)
    return Fraction(min(low, _binary32(low))), Fraction(max(high, _binary32(high)))


def _guard_target_stability(a1, a2):
    # Exact Jury inequalities over the full coefficient rectangle.
    a1_low, a1_high = _target_bounds(a1)
    a2_low, a2_high = _target_bounds(a2)
    if not (-1 < a2_low and a2_high < 1
            and 1 + a1_low + a2_low > 0 and 1 - a1_high + a2_low > 0):
        raise SecondOrderPrecisionError(
            "Second-order stability is not guaranteed after native float32 coefficient rounding "
            "at 48 kHz. No Vult export was generated."
        )


def second_order_model(graph):
    components = graph["components"]
    kinds = {part["kind"] for part in components}
    if "o" in kinds:
        kind = "sallen_key"
        label = "Unity-gain Sallen-Key low-pass"
        linear, quadratic = sallen_key_terms(graph)
        numerator = (1, 0, 0)
    else:
        output, linear, quadratic = series_rlc_terms(graph)
        response, numerator = {
            "c": ("low-pass", (1, 0, 0)),
            "r": ("band-pass", (0, linear, 0)),
            "l": ("high-pass", (0, 0, quadratic)),
        }[output]
        kind = "rlc_" + response.replace("-", "_")
        label = "Series RLC " + response
    return kind, label, second_order_source(label, linear, quadratic, numerator)


def series_rlc_terms(graph):
    inner = set(graph["nodes"]) - {"in", "out", "0"}
    path_error = "Use a single series path from IN to ground that passes through OUT."
    if len(inner) != 1 or len(graph["components"]) != 3:
        raise ValueError(path_error)
    stage, = inner
    parts = {part["kind"]: part for part in graph["components"]}
    if set(parts) != {"r", "l", "c"}:
        raise ValueError("Series RLC export requires one fixed resistor, one inductor, and one capacitor.")
    positions = {terminals(part): kind for kind, part in parts.items()}
    output_edge = frozenset(("out", "0"))
    if set(positions) != {frozenset(("in", stage)), frozenset((stage, "out")), output_edge}:
        raise ValueError(path_error)
    capacitance = parts["c"]["value"]
    return positions[output_edge], parts["r"]["value"] * capacitance, parts["l"]["value"] * capacitance


def sallen_key_terms(graph):
    components = graph["components"]
    amplifiers = [part for part in components if part["kind"] == "o"]
    if len(components) != 5 or len(amplifiers) != 1:
        raise ValueError("Sallen-Key export requires two fixed resistors, two capacitors and one ideal op-amp.")
    output, minus, plus = (pin["node"] for pin in amplifiers[0]["pins"])
    inner = set(graph["nodes"]) - {"in", "out", "0", plus}
    if output != "out" or minus != output or plus in {"in", "out", "0"} or len(inner) != 1:
        raise ValueError("Use an ideal unity-gain follower at OUT for the Sallen-Key circuit.")
    stage, = inner
    passive = {(part["kind"], terminals(part)): part["value"]
               for part in components if part["kind"] != "o"}
    positions = (("r", frozenset(("in", stage))), ("r", frozenset((stage, plus))),
                 ("c", frozenset((stage, "out"))), ("c", frozenset((plus, "0"))))
    if set(passive) != set(positions):
        raise ValueError("Use two series resistors to the follower input, a feedback capacitor from OUT "
                         "to the resistor junction and a capacitor from the follower input to ground.")
    r1, r2, feedback, ground = (passive[key] for key in positions)
    return (r1 + r2) * ground, r1 * r2 * feedback * ground


def terminals(part):
    return frozenset(pin["node"] for pin in part["pins"])


def second_order_source(label, linear, quadratic, numerator):
    # Apply s = 2*fs*(1-z^-1)/(1+z^-1) to both polynomials.
    k = 96_000
    p, q = linear * k, quadratic * k * k
    denominator = 1 + p + q
    if not math.isfinite(denominator) or min(p, q) <= 0:
        raise ValueError("The component values exceed the supported numerical range.")
    c0, c1, c2 = numerator
    u, v, w = c0 / denominator, c1 * k / denominator, c2 * k * k / denominator
    b0, b1, b2 = u + v + w, 2 * (u - w), u - v + w
    a1, a2 = (2 - 2 * q) / denominator, (1 - p + q) / denominator
    if not (abs(a2) < 1 and 1 + a1 + a2 > 0 and 1 - a1 + a2 > 0):
        raise SecondOrderPrecisionError("The rounded coefficients do not define a stable filter at 48 kHz.")
    _guard_target_stability(a1, a2)
    return f"""// {label}, bilinear transform at 48000 Hz.
fun filter_sample(x:real, setting:real) : real {{
  mem state_1;
  mem state_2;
  val y = ({b0:.16e}) * x + state_1;
  val next_1 = ({b1:.16e}) * x - ({a1:.16e}) * y + state_2;
  val next_2 = ({b2:.16e}) * x - ({a2:.16e}) * y;
  state_1 = next_1;
  state_2 = next_2;
  return y;
}}
fun process(x:real) : real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""


def experimental_sallen_key_delta_source(graph):
    """Observable-coordinate compensated low-pass recurrence, not an export profile.

    With velocity v = y[n-1] - y[n-2], the bilinear transfer is
    v' = v + b0*(x+2*x1+x2) - k*y - r*v, y' = y + v'.
    Compute the small k and r directly, without subtracting rounded
    direct-form coefficients near 1 or 2.
    """
    linear,quadratic=sallen_key_terms(graph)
    p,q=linear*96_000,quadratic*96_000**2
    d=1+p+q
    if not math.isfinite(d) or min(p,q)<=0:
        raise SecondOrderPrecisionError("Invalid compensated low-pass coefficients.")
    # Preserve the original direct-form target stability boundary.
    _guard_target_stability((2-2*q)/d,(1-p+q)/d)
    b0,k,r=1/d,4/d,2*p/d
    k_low,k_high=_target_bounds(k)
    r_low,r_high=_target_bounds(r)
    # Effective A=[[1-k,1-r],[-k,1-r]], with trace 2-k-r and
    # determinant 1-r. Exact Jury inequalities on rounded k/r.
    if not (k_low>0 and r_low>0 and r_high<2 and 4-k_high-2*r_high>0):
        raise SecondOrderPrecisionError("Compensated low-pass target stability is not guaranteed.")
    return f"""// Experimental observable-coordinate Sallen-Key, 48000 Hz.
fun filter_sample(x:real, setting:real) : real {{
  mem y;
  mem v;
  mem x1;
  mem x2;
  mem c_v;
  mem c_y;
  val inc_v = ({b0:.16e}) * (x + 2.0*x1 + x2) - ({k:.16e}) * y - ({r:.16e}) * v;
  val adjust_v = inc_v - c_v;
  val nv = v + adjust_v;
  val nc_v = (nv - v) - adjust_v;
  val adjust_y = nv - c_y;
  val ny = y + adjust_y;
  val nc_y = (ny - y) - adjust_y;
  c_v = nc_v;
  c_y = nc_y;
  v = nv;
  y = ny;
  x2 = x1;
  x1 = x;
  return ny;
}}
fun process(x:real) : real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""


def experimental_sallen_key_signed_delta_source(graph):
    """Choose an observable recurrence by the sign of the pole trace.

    q>=1 has nonnegative trace and uses the existing positive-delta
    realization. For q<1 the trace is negative: evolve e=y-x and
    w=e[n]+e[n-1] with alternating delta updates. The high-frequency
    complement avoids cancellation between nearly equal unit
    feedforward and feedback terms. This is not the default source.
    """
    linear,quadratic=sallen_key_terms(graph)
    p,q=linear*96_000,quadratic*96_000**2
    d=1+p+q
    if not math.isfinite(d) or min(p,q)<=0:
        raise SecondOrderPrecisionError("Invalid signed delta low-pass coefficients.")
    if q>=1:
        return experimental_sallen_key_delta_source(graph)
    _guard_target_stability((2-2*q)/d,(1-p+q)/d)
    k,r=4*q/d,2*p/d
    k_low,k_high=_target_bounds(k)
    r_low,r_high=_target_bounds(r)
    # For A=[[k-1,r-1],[k,r-1]], trace=k+r-2, det=1-r.
    # The same Jury inequalities apply to k and r.
    if not (k_low>0 and r_low>0 and r_high<2 and 4-k_high-2*r_high>0):
        raise SecondOrderPrecisionError("Alternating delta low-pass target stability is not guaranteed.")
    # E=H-1 has numerator -p*(1-z^-2)-q*(1-z^-1)^2, over d.
    # For an update around -old the previous rounding residual is
    # added (not subtracted), because the prior state changes sign.
    return f"""// Experimental alternating complementary Sallen-Key, 48000 Hz.
fun filter_sample(x:real, setting:real) : real {{
  mem e;
  mem w;
  mem x1;
  mem x2;
  mem c_w;
  mem c_e;
  val drive = -({p/d:.16e}) * (x - x2) - ({q/d:.16e}) * (x - 2.0*x1 + x2);
  val inc_w = drive + ({k:.16e}) * e + ({r:.16e}) * w;
  val adj_w = inc_w + c_w;
  val nw = -w + adj_w;
  val nc_w = (nw + w) - adj_w;
  val adj_e = nw + c_e;
  val ne = -e + adj_e;
  val nc_e = (ne + e) - adj_e;
  c_w = nc_w;
  c_e = nc_e;
  e = ne;
  w = nw;
  x2 = x1;
  x1 = x;
  return x + ne;
}}
fun process(x:real) : real {{ return filter_sample(x, 1.0); }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""

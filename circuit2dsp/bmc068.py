"""Ideal BMC068 five-input/two-output joint signal diagnostic."""


def ideal_mixer_source(mask, loads):
    """Return one five-input/two-output Vult tuple for a fixed jack mask.

    Each open input is grounded through its two resistor arms and contributes
    zero for the ideal virtual-ground summing stage. The output loads are
    explicit external assumptions, not part of the original module.
    """
    if not isinstance(mask, (list, tuple)) or len(mask) != 5 or any(type(x) is not bool for x in mask):
        raise ValueError("Declare five actual boolean input jack states.")
    if (not isinstance(loads, (list, tuple)) or len(loads) != 2
            or any(type(x) is not int or not 1000 <= x <= 100_000_000 for x in loads)):
        raise ValueError("Declare two integer resistive output loads from 1k to 100M ohms.")
    total = " + ".join(f"x{i}" for i, plugged in enumerate(mask, 1) if plugged) or "0.0"
    negative, positive = -loads[0]/(loads[0]+1000), loads[1]/(loads[1]+1000)
    return f"""
// BMC068: ideal five-input summing only; fixed jack state and loads.
fun mix(x1:real,x2:real,x3:real,x4:real,x5:real) {{
  val sum = {total};
  return (({negative:.17e})*sum, ({positive:.17e})*sum);
}}
fun process(x:real):real {{ val (n,p)=mix(x,x,x,x,x); return n; }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""

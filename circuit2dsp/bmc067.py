"""Explicit opt-in ideal four-channel signal prototype for the BMC067 drawing.

This does not qualify the physical complete module: the source audit has
unresolved BOM and connector-pin information. Do not use as an automatic
drawing export or substitute for finite TL074 behavior.
"""


def ideal_quad_source(loads):
    """Generate an actual Vult four-input/four-output tuple for declared loads.

    Each independent signal path uses the drawing's 100k input and feedback
    resistors and 1k output series resistor. The load is a user assumption,
    not a missing source component. Both source and amplifier are ideal.
    """
    if (not isinstance(loads, (tuple, list)) or len(loads) != 4
            or any(type(load) is not int or not 1000 <= load <= 100_000_000 for load in loads)):
        raise ValueError("Declare exactly four integer resistive loads from 1k to 100M ohms.")
    gains = [-load/(load+1000) for load in loads]
    terms = ", ".join(f"({gain:.17e}) * x{i}" for i,gain in enumerate(gains,1))
    return f"""
// BMC067: ideal signal scope only; four distinct inputs and outputs.
// No finite op-amp, supply, jack contact or physical fidelity claim.
fun quad(x1:real,x2:real,x3:real,x4:real) {{ return ({terms}); }}
fun process(x:real):real {{ val (a,b,c,d)=quad(x,x,x,x); return a; }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""

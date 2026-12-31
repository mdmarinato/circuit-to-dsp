"""Explicit ideal Eurobuffer normalized-jack twelve-output diagnostic."""

def ideal_fanout_source(mask, loads):
    """One actual four-input/twelve-output Vult tuple with fixed jack state.

    The manual describes each open input after the first as normalized to its
    left neighbor. The first input is not normalized; do not infer a missing
    voltage from a floating jack. Loads are application assumptions, all
    follower amplifiers ideal. This is not a full physical source certificate.
    """
    if not isinstance(mask, (list, tuple)) or len(mask) != 4 or any(type(x) is not bool for x in mask):
        raise ValueError("Declare four actual boolean jack states.")
    if not mask[0]:
        raise ValueError("First input is floating; full-output qualification refused.")
    if (not isinstance(loads,(tuple,list)) or len(loads)!=12
            or any(type(x) is not int or not 1000<=x<=100_000_000 for x in loads)):
        raise ValueError("Declare 12 integer resistive loads from 1k to 100M ohms.")
    selected = 0
    terms = []
    for channel, plugged in enumerate(mask):
        if plugged:
            selected = channel
        for load in loads[channel*3:channel*3+3]:
            gain = load/(load+1000)
            terms.append(f"({gain:.17e}) * x{selected+1}")
    result = ", ".join(terms)
    names = ",".join(f"y{i}" for i in range(12))
    return f"""
// BMC037: ideal source-derived signal routing only. Fixed jack state and loads.
fun fanout(x1:real,x2:real,x3:real,x4:real) {{ return ({result}); }}
fun process(x:real):real {{ val ({names})=fanout(x,x,x,x); return y0; }}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""

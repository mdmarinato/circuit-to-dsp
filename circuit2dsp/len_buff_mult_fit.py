"""Six-output discrete approximation to the fitted analog follower, not a device model."""
import math

RATES=(48000,96000,192000,384000)


def coefficients(gain,pole_hz,rate):
    if rate not in RATES or not all(type(v) in (float,int) and math.isfinite(v) and v>0 for v in (gain,pole_hz)):
        raise ValueError("Require finite positive fitted parameters and an enumerated rate.")
    k=rate/(math.pi*pole_hz)
    return gain/(1+k),(k-1)/(k+1)


def joint_source(fits,rate):
    """Inputs are the two already-loaded modeled op-amp input nodes."""
    if len(fits)!=6 or [r["output"] for r in fits]!=list(range(1,7)) or len({r["rail_v"] for r in fits})!=1:
        raise ValueError("Require one ordered six-output rail population.")
    lines=["// Fitted bilinear followers. Inputs are modeled input-node voltages.",
           "fun route(a:real,b:real) {"]
    lines += ["  mem prev_a;", "  mem prev_b;"]+[f"  mem state{i};" for i in range(1,7)]
    for i,r in enumerate(fits,1):
        k,p=coefficients(r["gain"],r["pole_hz"],rate)
        x="a" if i<=3 else "b"
        lines += [f"  val y{i} = {k:.17e} * ({x} + prev_{x}) + {p:.17e} * state{i};",
                  f"  state{i} = y{i};"]
    lines += ["  prev_a = a;", "  prev_b = b;", "  return (y1,y2,y3,y4,y5,y6);","}",
        "fun process(x:real):real { val (a,b,c,d,e,f)=route(x,x); return a; }",
        "fun noteOn(note:int, velocity:int, channel:int) {}",
        "fun noteOff(note:int, channel:int) {}",
        "fun controlChange(control:int, value:int, channel:int) {}"]
    return "\n".join(lines)+"\n"


def external_source(fits,rate,mask):
    """Fixed jack mask with explicit ideal normal contacts and 1k/1M loading.

    The 1 kΩ external sources and source's 1 MΩ input resistors are modeled;
    active input impedance, LED paths, and all package effects are omitted.
    """
    if not isinstance(mask,(list,tuple)) or len(mask)!=2 or any(type(x) is not bool for x in mask):
        raise ValueError("Require two explicit boolean insertion states.")
    underlying=joint_source(fits,rate)
    # If J5 is normalled, the two 1 MΩ input resistors are in parallel.
    a_gain=500000/501000 if not mask[1] else 1000000/1001000
    a=f"{a_gain:.17e} * external_a" if mask[0] else "0.0"
    b=f"{1000000/1001000:.17e} * external_b" if mask[1] else "a"
    return underlying.replace("fun route(a:real,b:real) {",
            f"fun route(external_a:real,external_b:real) {{\n  val a = {a};\n  val b = {b};")

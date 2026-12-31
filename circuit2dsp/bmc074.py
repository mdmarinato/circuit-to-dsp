"""Opt-in BMC074 ideal two-channel loaded affine signal prototype."""


def ideal_dual_affine_source(loads):
    """Generate two independent signal controls and four signed output ports.

    Loads are explicit external assumptions; symmetric ideal +/-12 V rails.
    The host must call controls_valid before each quad call. The model is not
    a physical TL074 or calibrated pot response, and is not a source certificate.
    """
    if (not isinstance(loads,(list,tuple)) or len(loads)!=4
            or any(type(x) is not int or not 1000<=x<=100_000_000 for x in loads)):
        raise ValueError("Declare four integer resistive output loads from 1k to 100M ohms.")
    factors=[load/(load+1000) for load in loads]
    return f"""
// BMC074 ideal loaded two-channel affine signals, not physical qualification.
fun controls_valid(p1:real,q1:real,p2:real,q2:real):bool {{
  return p1>=0.0 && p1<=1.0 && q1>=0.0 && q1<=1.0 &&
         p2>=0.0 && p2<=1.0 && q2>=0.0 && q2<=1.0;
}}
fun affine(x:real,p:real,q:real):real {{
  val low = 47000.0+100000.0*q;
  val high = 47000.0+100000.0*(1.0-q);
  val vth = 12.0*(low-high)/(low+high);
  val rth = low*high/(low+high);
  val gain = -100000.0*p/(47000.0+100000.0*p*(1.0-p));
  val offset = -100000.0*vth/(100000.0+rth);
  return gain*x+offset;
}}
fun quad(x1:real,x2:real,p1:real,q1:real,p2:real,q2:real) {{
  val a=affine(x1,p1,q1);
  val b=affine(x2,p2,q2);
  return (({factors[0]:.17e})*a,(-{factors[1]:.17e})*a,
          ({factors[2]:.17e})*b,(-{factors[3]:.17e})*b);
}}
fun process(x:real):real {{
  val (n1,p1,n2,p2)=quad(x,x,1.0,0.5,1.0,0.5);
  return n1;
}}
fun noteOn(note:int, velocity:int, channel:int) {{}}
fun noteOff(note:int, channel:int) {{}}
fun controlChange(control:int, value:int, channel:int) {{}}
"""

"""Bounded ideal loaded-blend signal transfer, not a complete hardware model.

Four independent normalized voltage inputs; two electrical position controls.
Fixed ideal amplifiers, 100k input/summing/pot nominal resistances, 220k
second feedback, zero source resistance and 100k output load. The controls
are electrical fractions, not physical shaft positions.
"""
PROFILE_ID = "ideal-loaded-blend-100k-load-v1"
LIMIT=1.
VULT_SOURCE="""// Generic loaded blend ideal signal transfer; not a complete circuit.
fun branch(f:real):real { return f / (1.0 + 2.0*f); }
fun blend(l:real,r:real,f:real):real { return (2.2 * (l*branch(f)+r*branch(1.0-f))) * (100.0/101.0); }
fun route(l1:real,r1:real,l2:real,r2:real,f1:real,f2:real) { return (blend(l1,r1,f1),blend(l2,r2,f2)); }
fun process(x:real):real { return blend(x,0.0,0.5); }
fun noteOn(note:int,velocity:int,channel:int) {}
fun noteOff(note:int,channel:int) {}
fun controlChange(control:int,value:int,channel:int) {}
"""

def validate_frame(frame):
    """Fail closed before any ideal-route invocation."""
    if not isinstance(frame,(tuple,list))or len(frame)!=6 or any(type(x) not in (int,float)for x in frame):
        raise ValueError("Require six finite signal/control scalars.")
    if any(not -LIMIT<=x<=LIMIT for x in frame[:4]) or any(not 0<=x<=1 for x in frame[4:]):
        raise ValueError("Outside ideal loaded blend signal/control scope.")
    return tuple(float(x)for x in frame)

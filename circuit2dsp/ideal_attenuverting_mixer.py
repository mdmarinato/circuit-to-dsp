"""Original generic five-input ideal loaded attenuverting mixer, not complete hardware."""
PROFILE_ID="ideal-five-cell-inverting-mixer-1k-100k-v1"
VULT_SOURCE="""// Generic ideal five-cell signed transfer; fixed 1k source and 100k load.
fun cell(x:real,f:real):real {
  val terminal = x / (1.0 + 0.01 + 0.005*(1.0-f));
  return (2.0*f-1.0)*terminal;
}
fun route(x1:real,x2:real,x3:real,x4:real,x5:real,f1:real,f2:real,f3:real,f4:real,f5:real) {
  val a=cell(x1,f1); val b=cell(x2,f2); val c=cell(x3,f3); val d=cell(x4,f4); val e=cell(x5,f5);
  return (a,b,c,d,e,0.0-(a+b+c+d+e)*(100.0/101.0));
}
fun process(x:real):real { return 0.0-cell(x,0.0)*(100.0/101.0); }
fun noteOn(note:int,velocity:int,channel:int) {}
fun noteOff(note:int,channel:int) {}
fun controlChange(control:int,value:int,channel:int) {}
"""

def validate_frame(frame):
    if not isinstance(frame,(tuple,list)) or len(frame)!=10 or any(type(v) not in (int,float) for v in frame):
        raise ValueError("Require five signals and five independent electrical fractions")
    if any(not -.1<=v<=.1 for v in frame[:5]) or any(not 0<=v<=1 for v in frame[5:]):
        raise ValueError("Outside fixed generic ideal input/control range")
    return tuple(float(v) for v in frame)

"""Original generic ten-cell loaded ideal reference, not complete hardware."""
from circuit2dsp.ideal_attenuverting_mixer import VULT_SOURCE as FIVE_SOURCE

PROFILE_ID = "ideal-ten-cell-mx-inverting-mixer-1k-100k-v1"
# Reuse the already qualified original generic cell, with independent controls.
CELL = FIVE_SOURCE[FIVE_SOURCE.index("fun cell"):FIVE_SOURCE.index("fun route")]
ARGS = ",".join(f"{kind}{i}:real" for kind in ("x", "f") for i in range(10))
CELLS = "\n".join(f"  val c{i}=cell(x{i},f{i});" for i in range(10))
names = [f"c{i}" for i in range(10)]
summed = "+".join(names)
donor = "+".join(names[5:])
VULT_SOURCE = (
    "// Generic ten-cell ideal transfer; fixed 1k source and 100k load.\n"
    + CELL + f"fun route({ARGS}) {{\n{CELLS}\n"
    + f"  return ({','.join(names)},0.0-({summed})*(100.0/101.0),({donor})/100000.0);\n"
    + "}\n"
    + "fun process(x:real):real { return 0.0-cell(x,0.0)*(100.0/101.0); }\n"
    + "fun noteOn(note:int,velocity:int,channel:int) {}\n"
    + "fun noteOff(note:int,channel:int) {}\n"
    + "fun controlChange(control:int,value:int,channel:int) {}\n"
)


def validate_frame(frame):
    if not isinstance(frame, (list, tuple)) or len(frame) != 20 or any(type(v) not in (int, float) for v in frame):
        raise ValueError("Require ten signals and ten independent electrical fractions")
    if any(not -.1 <= v <= .1 for v in frame[:10]) or any(not 0 <= v <= 1 for v in frame[10:]):
        raise ValueError("Outside fixed generic ideal input/control range")
    return tuple(float(v) for v in frame)

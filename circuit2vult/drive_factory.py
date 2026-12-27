"""Recognize a single static antiparallel diode stage and emit portable C99."""
import argparse
from dataclasses import dataclass
import math
from pathlib import Path
import re

from .schmitt_factory import MAX_BYTES, positive

# Use the same fixed temperature as the existing Shockley circuit back end.
THERMAL_V = 8.617333262145e-5 * 300.15
NODE = r"[a-z0-9_]+"
VALUE = r"[a-z0-9.+-]+"
MAX_INPUT = 2.0


@dataclass(frozen=True)
class Drive:
    ohms: float
    isat: float
    emission: float

    @property
    def thermal(self):
        return self.emission * THERMAL_V

    @property
    def scale(self):
        return 2 * self.ohms * self.isat


def compile_drive(data: bytes) -> Drive:
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Expected a SPICE deck of at most 8 KiB.")
    body = [line.strip().lower() for line in data.decode("ascii").splitlines()[1:]
            if line.strip() and not line.lstrip().startswith("*")]
    if len(body) != 5 or body.pop() != ".end":
        raise ValueError("Expected one series resistor, two opposed diodes, one model, and .end.")
    branches, model = {}, None
    for row in body:
        declaration = re.fullmatch(rf"\.model\s+({NODE})\s+d\s*\((.*)\)",row,re.ASCII)
        if declaration:
            if model is not None:
                raise ValueError("Use one shared model for both diodes.")
            pairs = re.split(r"[ \t,]+",declaration[2].strip())
            settings = {}
            for item in pairs:
                m = re.fullmatch(rf"(is|n)=({VALUE})",item,re.ASCII)
                if not m or m[1] in settings:
                    raise ValueError("Only literal IS and N are supported.")
                settings[m[1]] = positive(m[2])
            if settings.keys() != {"is","n"}:
                raise ValueError("Specify both IS and N.")
            model = declaration[1], settings
            continue
        branch = re.fullmatch(rf"([rd][a-z0-9_]+)\s+({NODE})\s+({NODE})\s+({VALUE})",row,re.ASCII)
        if not branch or branch[1] in branches:
            raise ValueError("Unknown directive or duplicate/malformed component.")
        branches[branch[1]] = branch[2],branch[3],branch[4]
    resistors = [p for name,p in branches.items() if name[0] == "r"]
    diodes = [p for name,p in branches.items() if name[0] == "d"]
    if len(resistors)!=1 or len(diodes)!=2 or model is None:
        raise ValueError("Use one resistor and two diodes sharing the declared model.")
    a,b,r = resistors[0]
    if {a,b}!={"in","out"} or set(diodes)!={("0","out",model[0]),("out","0",model[0])}:
        raise ValueError("Connect the resistor from IN to OUT and the opposed pair from OUT to ground.")
    drive = Drive(positive(r),model[1]["is"],model[1]["n"])
    if not (10 <= drive.ohms <= 1e6 and 1e-14 <= drive.isat <= 1e-5 and 1 <= drive.emission <= 3):
        raise ValueError("Use 10 Ω–1 MΩ, 10 fA–10 µA IS, and N between 1 and 3.")
    return drive


def solve(model: Drive, x: float) -> float:
    if not math.isfinite(x):
        return 0
    mag = min(abs(x),MAX_INPUT)
    lo,hi = 0.0,mag
    for _ in range(45):
        v = (lo+hi)*.5
        if v + model.scale * math.sinh(v / model.thermal) < mag:
            lo = v
        else:
            hi = v
    return math.copysign((lo+hi)*.5,x)


def emit_drive_c(model: Drive) -> str:
    return f"""/* Original static mono antiparallel diode drive, nominal 27 C.
 * Input and output in volts. Input limited to +/-{MAX_INPUT:g} V; nonfinite -> silence.
 * drive_transfer: raw static pointwise circuit transfer.
 * drive_next: optional first-order antiderivative antialiasing (ADAA);
 * it averages across successive inputs and changes the high-frequency response.
 */
#include <math.h>
double drive_transfer(double x) {{
    if (!isfinite(x)) return 0;
    const double mag = fmin(fabs(x),{MAX_INPUT!r});
    double lo=0, hi=mag;
    for (unsigned i=0; i<45; ++i) {{
        const double v=(lo+hi)*.5;
        if (v + {model.scale!r} * sinh(v / {model.thermal!r}) < mag) lo=v;
        else hi=v;
    }}
    return copysign((lo+hi)*.5,x);
}}

/* F'(x)=drive_transfer(x) within the stated input interval. Express
 * F in terms of the solved junction voltage v to avoid numerical integration. */
static double drive_area(double v) {{
    const double a = v/{model.thermal!r};
    const double half = sinh(.5*a);
    return .5*v*v + {model.scale!r} * (v*sinh(a) - 2*{model.thermal!r}*half*half);
}}

typedef struct {{double previous, area; int primed;}} DriveState;

void drive_reset(DriveState *s) {{ *s=(DriveState){{0}}; }}

double drive_next(DriveState *s, double input) {{
    if (!isfinite(input)) {{drive_reset(s); return 0;}}
    const double x = fmax(-{MAX_INPUT!r},fmin({MAX_INPUT!r},input));
    const double v = drive_transfer(x), area = drive_area(v);
    const double d = x-s->previous;
    const double output = !s->primed ? v :
        fabs(d) < 1e-3 ? drive_transfer(.5*(x+s->previous)) : (area-s->area)/d;
    s->previous=x; s->area=area; s->primed=1;
    return output;
}}
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuit", type=Path)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        if args.source.suffix != ".c":
            raise ValueError("The output must be a .c file.")
        with args.circuit.open("rb") as f:
            c_source = emit_drive_c(compile_drive(f.read(MAX_BYTES+1)))
        with args.source.open("x", encoding="ascii") as f:
            f.write(c_source)
    except (ValueError, OSError) as error:
        parser.error(str(error))

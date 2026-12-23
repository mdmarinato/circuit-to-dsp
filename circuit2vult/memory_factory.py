"""Strict recognizer and portable C99 export for a two-reservoir leveler."""

import argparse
from dataclasses import dataclass
from pathlib import Path
import re

from .compressor_factory import NODE, VALUE, RECTIFIER, OUTPUT
from .schmitt_factory import MAX_BYTES, positive


GAIN = rf"v=exp\(-({VALUE})\*v\(({NODE})\)-({VALUE})\*v\(({NODE})\)\)"
LEVELER_STATE_DECLARATION = "typedef struct {double fast, slow, a, b;} Leveler;"


@dataclass(frozen=True)
class Leveler:
    fast_seconds: float
    slow_seconds: float
    fast_weight: float
    slow_weight: float


def compile_leveler(data: bytes) -> Leveler:
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("Expected a circuit of at most 8 KiB.")
    lines = [row.lower().strip() for row in data.decode("ascii").splitlines()[1:]
             if row.strip() and not row.lstrip().startswith("*")]
    if len(lines) != 8 or lines.pop() != ".end":
        raise ValueError("Expected two RC reservoirs, three behavioral blocks and .end.")
    components = {}
    for row in lines:
        m = re.fullmatch(rf"([brc][a-z0-9_]+)\s+({NODE})\s+({NODE})\s+([^\s]+)",row,re.ASCII)
        if not m or m[1] in components:
            raise ValueError("Unknown directive or duplicate/malformed component.")
        components[m[1]] = m[2],m[3],m[4]
    sources = [entry for ref,entry in components.items() if ref[0]=="b"]
    resistors = [entry for ref,entry in components.items() if ref[0]=="r"]
    capacitors = [entry for ref,entry in components.items() if ref[0]=="c"]
    if (len(sources),len(resistors),len(capacitors))!=(3,2,2):
        raise ValueError("Expected one rectifier, one gain law, one output and two RC paths.")

    def find(rule):
        matches = [(p,n,*m.groups()) for p,n,v in sources if (m:=re.fullmatch(rule,v,re.ASCII))]
        if len(matches)!=1:
            raise ValueError("The rectifier, gain law and signed output must match the supported expressions.")
        return matches[0]
    rect,rg,signal=find(RECTIFIER)
    gain,gg,w1,n1,w2,n2=find(GAIN)
    out,og,source,gain_source=find(OUTPUT)
    if (rg,gg,og)!=("0","0","0") or signal!=source or gain!=gain_source or len(
            {"0",rect,signal,gain,out,n1,n2})!=7:
        raise ValueError("The audio, sidechain and reservoir nodes must be wired separately.")
    caps = {n:positive(value) for n,g,value in capacitors if g=="0"}
    if caps.keys()!={n1,n2}:
        raise ValueError("Ground one capacitor at each of the two gain-control nodes.")
    resistances = {}
    for a,b,value in resistors:
        if b==rect:
            a,b=b,a
        if a!=rect or b not in caps or b in resistances:
            raise ValueError("Each reservoir must get its own resistor from the rectifier.")
        resistances[b]=positive(value)
    (f,wf),(s,ws)=sorted([(resistances[n1]*caps[n1],positive(w1)),
                         (resistances[n2]*caps[n2],positive(w2))])
    if not (.002 <= f <= .25 and 3*f <= s <= 5 and .05 <= wf <= 5 and .05 <= ws <= 5):
        raise ValueError("Use distinct fast and slow exposures and bounded positive weights.")
    return Leveler(f,s,wf,ws)


def emit_leveler_c(m: Leveler):
    return f"""/* Original two-reservoir mono leveler, not a measured electrical optical cell.
 * Input/output in volts; finite input contract +/-2 V, other inputs limited.
 * Both relaxation states are private per instance. No allocation or lookahead.
 * Output gain uses pre-update states; the input is then held for one sample.
 */
#include <math.h>
{LEVELER_STATE_DECLARATION}

int leveler_init(Leveler *s,double rate) {{
    if (!s || !isfinite(rate) || rate<44100 || rate>96000) return 0;
    s->fast=0; s->slow=0;
    s->a=-expm1(-1/(rate*{m.fast_seconds!r}));
    s->b=-expm1(-1/(rate*{m.slow_seconds!r}));
    return 1;
}}
void leveler_reset(Leveler *s) {{s->fast=0; s->slow=0;}}
double leveler_gain(const Leveler *s) {{
    return exp(-{m.fast_weight!r}*s->fast-{m.slow_weight!r}*s->slow);
}}
double leveler_next(Leveler *s,double signal) {{
    const double x=isfinite(signal) ? fmax(-2.,fmin(2.,signal)) : 0.;
    const double mag=fabs(x), y=x*leveler_gain(s);
    s->fast+=s->a*(mag-s->fast);
    s->slow+=s->b*(mag-s->slow);
    return y;
}}
"""


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuit",type=Path)
    parser.add_argument("target",type=Path)
    args=parser.parse_args()
    try:
        if args.target.suffix!=".c":
            raise ValueError("Output must be a .c file.")
        with args.circuit.open("rb") as src:
            code=emit_leveler_c(compile_leveler(src.read(MAX_BYTES+1)))
        with args.target.open("x",encoding="ascii") as dst:
            dst.write(code)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))

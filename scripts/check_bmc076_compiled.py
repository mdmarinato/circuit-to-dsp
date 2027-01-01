"""Actual JS and generated C++ over the same digital possibilities as the oracle."""
import json
from hashlib import sha256
from scripts.check_bmc076_logic import TABLE, BINARY, audit
from scripts.check_bmc077_compiled import SOURCE as DAC, render

# Three selector bits choose an alternative on the bench, never on the board.
SOURCE = """fun op(x:real,y:real,u:real,v:real,w:real):real {
  val both=x*y;
  val either=x+y-both;
  val diff=either-both;
  val first=if (w>0.0) then either else both;
  val second=if (w>0.0) then 1.0-both else diff;
  val last=if (w>0.0) then 1.0-diff else 1.0-either;
  return if (u>0.0) then last else (if (v>0.0) then second else first);
}
fun route(x:real,a:real,b:real,c:real,u:real,v:real,w:real) {
  return (op(x,a,u,v,w),op(x,b,u,v,w),op(x,c,u,v,w));
}
fun process(x:real):real { val (a,b,c)=route(x,0.0,0.0,0.0,0.0,0.0,0.0); return a; }
""" + DAC[DAC.index("fun noteOn"):]


def measure():
    keys = [(kind, word) for kind in TABLE for word in BINARY]
    frames = [word+tuple(map(int, f"{i:03b}")) for i in range(6) for word in BINARY]
    want = audit()
    result = {}
    for host, values in render(SOURCE, frames, 7).items():
        if any(x not in (0, 1) for row in values for x in row):
            raise ValueError("Nonbinary result")
        rows = dict(zip(keys, (tuple(map(int, row)) for row in values), strict=True))
        actual = audit(lambda k, w: rows[k, w])
        if actual != want:
            raise ValueError("Joint masks differ")
        result[host] = {k: sha256(bytes(m)).hexdigest() for k, m in actual.items()}
    return {"source_sha256": sha256(SOURCE.encode()).hexdigest(), "hosts": result,
            "settled_words_per_host": len(keys), "joint_masks_per_host": sum(map(len, want.values())),
            "ambiguous": sum(v.bit_count() > 1 for m in want.values() for v in m),
            "analog_and_timing_verified": False, "plugin_verified": False}


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))

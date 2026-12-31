"""Internal isolated ngspice AC reference worker; one authored deck per process."""
import json
import math
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from circuit2dsp.spice_runtime import load_spice

VECTOR=re.compile(r"[vi]\([A-Za-z0-9]+\)")


def measure(deck,frequencies,vector_names):
    if (type(deck) is not str or not frequencies
            or not all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in frequencies)
            or not vector_names or not all(type(v) is str and VECTOR.fullmatch(v) for v in vector_names)):
        raise ValueError("Invalid isolated AC reference request.")
    spice=load_spice()
    spice.ngSpice_Init(*([None]*7))

    def command(text):
        if spice.ngSpice_Command(text.encode()):
            raise RuntimeError(f"ngspice command failed: {text}")

    # These settings are explicit even though each deck receives a fresh
    # process. Never rely on mutable library state from another circuit.
    command("unset wr_singlescale")
    command("set numdgt=16")
    with TemporaryDirectory() as tmp:
        circuit=Path(tmp)/"branch.cir"
        result=Path(tmp)/"response.txt"
        circuit.write_text(deck)
        command(f"source {circuit}")
        readings=[]
        vectors=" ".join(vector_names)
        for frequency in frequencies:
            command(f"ac lin 1 {frequency:.12g} {frequency:.12g}")
            result.unlink(missing_ok=True)
            command(f"wrdata {result} {vectors}")
            fields=list(map(float,result.read_text().split()))
            if len(fields)!=3*len(vector_names):
                raise ValueError("Incomplete ngspice response.")
            row=[]
            for offset in range(0,len(fields),3):
                actual,real,imag=fields[offset:offset+3]
                if not math.isclose(actual,frequency,rel_tol=1e-8) or not math.isfinite(real) or not math.isfinite(imag):
                    raise ValueError("ngspice returned an unexpected or nonfinite response.")
                row.append([real,imag])
            readings.append(row)
    return readings


def main():
    request=json.load(sys.stdin)
    result=measure(request["deck"],request["frequencies"],request["vectors"])
    print(json.dumps(result,allow_nan=False))


if __name__=="__main__":
    main()

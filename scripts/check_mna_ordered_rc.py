"""Ordered pair passive RC, complete graph probes and nonimpulse reference."""
import json
import subprocess

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse

Part=active.Part
Case=active.Case


def fixture(name,kind,r1,r2,c1,c2,*,reverse=False):
    rs={"grounded":(("in","middle"),("middle","out")),
        "floating":(("middle","0"),("out","0")),
        "mixed":(("middle","out"),("out","0"))}[kind]
    cs={"grounded":(("middle","0"),("out","0")),
        "floating":(("in","middle"),("middle","out")),
        "mixed":(("in","middle"),("out","0"))}[kind]
    if reverse:
        cs=tuple(x[::-1] for x in cs)
    return Case(name,(active.VIN,Part("R1","R",rs[0],r1),Part("R2","R",rs[1],r2),
                      Part("C1","C",cs[0],c1),Part("C2","C",cs[1],c2)))


POPULATION=(
    fixture("grounded","grounded",10000.,20000.,47e-9,68e-9),
    fixture("grounded_asym","grounded",2200.,47000.,10e-9,100e-9),
    fixture("floating","floating",10000.,20000.,47e-9,68e-9),
    fixture("floating_reverse","floating",4700.,33000.,100e-9,22e-9,reverse=True),
    fixture("mixed","mixed",10000.,22000.,47e-9,22e-9),
    fixture("mixed_reverse","mixed",3300.,47000.,33e-9,68e-9,reverse=True),
)
CONTROL=Case("parallel_dependent",(active.VIN,Part("R1","R",("out","0"),10000.),
                                   Part("C1","C",("in","out"),47e-9),Part("C2","C",("out","in"),68e-9)))


def control():
    try:reduce_independent_storage(active.build(CONTROL),"out")
    except ValueError as exc:
        return {"name":CONTROL.name,"status":"guarded" if "dependent or redundant" in str(exc) else "blocked","reason":str(exc)}
    return {"name":CONTROL.name,"status":"failed","reason":"Dependent capacitor states were accepted."}


def evaluate(case):
    # The existing raw independent-storage guard continues to be mandatory.
    reduce_independent_storage(active.build(case),"out")
    ordinary=active.evaluate(case)
    ordered=active.evaluate(case,equilibrate=True,two_word=True,ordered=True)
    temporal=nonimpulse.evaluate(case)
    complete=ordered["status"]=="passed" and temporal["status"]=="passed"
    return {"name":case.name,"status":"passed" if complete else "incomplete",
            "ordinary_impulse":ordinary,"ordered_impulse":ordered,"nonimpulse":temporal}


def run():
    rows=[]
    for case in POPULATION:
        try:rows.append(evaluate(case))
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    guard=control()
    return {"scope":"ordered two-state passive RC offline research; no product change",
            "population":len(rows),"status":"passed" if guard["status"]=="guarded" and all(r["status"]=="passed" for r in rows) else "incomplete",
            "control":guard,"cases":rows}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()

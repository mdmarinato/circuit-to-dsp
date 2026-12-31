"""Separate algebraically equilibrated study on all six frozen active fixtures."""
import json
import subprocess
from scripts import check_mna_active_conservation as active


def run():
    rows=[]
    for case in active.POPULATION:
        try:
            result=active.evaluate(case,equilibrate=True)
            result["js_qualified"]=all(p["js_passed"] for p in result["probes"].values()) and result["conservation"]["reference"]["passed"] and result["conservation"]["js"]["passed"]
            rows.append(result)
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name,"status":"blocked","js_qualified":False,"reason":str(exc)})
    return {"scope":"experimental power-of-two equilibrated algebraic elimination; no product change",
            "status":"passed" if all(r["status"]=="passed" for r in rows) else "incomplete",
            "population":len(rows),"js_qualified":sum(r["js_qualified"] for r in rows),"cases":rows}


def main():
    result=run();print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="passed" else 1)


if __name__=="__main__":
    main()

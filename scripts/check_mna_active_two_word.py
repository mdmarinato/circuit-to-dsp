"""Separate two-word active MNA experiment; scalar output limits unchanged."""
import argparse
import json
import subprocess

from scripts import check_mna_active_conservation as active


def run(*,ordered=False):
    rows=[]
    for case in active.POPULATION:
        try:
            result=active.evaluate(case,equilibrate=True,two_word=True,ordered=ordered)
            rows.append(result)
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    return {"scope":"experimental ordered two-word internal MNA state; scalar output; no new profile" if ordered else "experimental two-word internal MNA state; scalar output; no new profile",
            "status":"passed" if all(r["status"]=="passed" for r in rows) else "incomplete",
            "population":len(rows),"cases":rows}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ordered",action="store_true",help="Explicit operation-boundary candidate")
    args=parser.parse_args()
    report=run(ordered=args.ordered)
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()

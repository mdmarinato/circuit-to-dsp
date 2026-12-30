"""Separate two-word active MNA experiment; scalar output limits unchanged."""
import json
import subprocess

from scripts import check_mna_active_conservation as active


def run():
    rows=[]
    for case in active.POPULATION:
        try:
            result=active.evaluate(case,equilibrate=True,two_word=True)
            rows.append(result)
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name,"status":"blocked","reason":str(exc)})
    return {"scope":"experimental two-word internal MNA state; scalar output; no new profile",
            "status":"passed" if all(r["status"]=="passed" for r in rows) else "incomplete",
            "population":len(rows),"cases":rows}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()

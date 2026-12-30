"""Prospective ordered series RLC boundary cases, no converter profile change."""
import json
import subprocess

from scripts import check_mna_series_variants as original
from scripts import check_mna_ordered_series as study


STRATA=(
    original.Stratum("moderately_underdamped",47.,.01,100e-9,("47","10m","100n")),
    original.Stratum("weakly_damped",4.7,.01,100e-9,("4.7","10m","100n")),
    original.Stratum("slow_loaded",3300.,1.,1e-6,("3.3k","1","1u")),
    original.Stratum("ultrasonic",1000.,100e-6,1e-9,("1k","100u","1n")),
    original.Stratum("near_nyquist",150.,.001,47e-9,("150","1m","47n")),
)
POPULATION=tuple((case,order,False) for case in STRATA for order in original.ORDERS[:2])+((original.GUARD,original.ORDERS[0],True),)


def run():
    rows=[]
    for case,order,guard in POPULATION:
        try:
            row=study.evaluate(case,order,guard)
            if not guard and row["status"]=="blocked" and row.get("reason")=="Two-state coefficient or pole exceeds experimental bounds.":
                row["status"]="original_guarded"
            rows.append(row)
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name+"-"+"".join(order),"expected_guard":guard,"status":"blocked","reason":str(exc)})
    probes=[p for row in rows for p in row.get("probes",{}).values()]
    summaries={form:{"measured":len(probes),"js_passed":sum(p["forms"][form]["js_passed"] for p in probes),
                    "native_passed":sum(p["forms"][form]["native_passed"] for p in probes)} for form in ("single","ordered")}
    counts={status:sum(r["status"]==status for r in rows) for status in ("passed","guarded","original_guarded","incomplete","blocked","failed")}
    return {"scope":"prospective ordered series mixed-unit boundary cases; no product change",
            "population":len(rows),"status":"passed" if counts["guarded"]==1 and counts["passed"]+counts["original_guarded"]==10 and counts["passed"]>0 else "incomplete",
            "counts":counts,"summary":summaries,"cases":rows}


def main():
    report=run()
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()

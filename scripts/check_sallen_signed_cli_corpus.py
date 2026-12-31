"""Replay the signed Sallen-Key evidence population through the actual CLI."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.second_order import second_order_model
from scripts.check_mna_sallen_key import deck
from scripts.check_sallen_signed_migration import POPULATION
from scripts.verify_sallen_signed_receipt import verify

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/"circuit2vult/circuit2vult.py"
EXPECTED_REFUSALS=frozenset({"boundary_high_q_below","boundary_high_q_above",
                             "fast_weak_damping","boundary_high_q_below-reversed"})


def evaluate(case,reverse=False):
    name=case.name+("-reversed" if reverse else "")
    data=deck(case,reverse=reverse)
    graph=read_uploaded_netlist(data)
    expected_refusal=name in EXPECTED_REFUSALS
    row={"name":name,"input_sha256":sha256(data).hexdigest(),
         "expected":"refused" if expected_refusal else "published"}
    with TemporaryDirectory(prefix="c2d-signed-cli-corpus-") as tmp:
        path,out=Path(tmp)/"owned.cir",Path(tmp)/"out"
        path.write_bytes(data)
        call=subprocess.run([sys.executable,str(CLI),str(path),"--signed-sallen-key","--out",str(out)],
                            cwd=ROOT,text=True,capture_output=True,timeout=120)
        try:
            summary=json.loads(call.stdout)
            if call.returncode!=0:
                evidence=summary["sallen_precision"]["comparison"]
                refused=(not out.exists() and summary["status"]=="failed"
                         and summary["sallen_precision"]["status"]=="failed"
                         and not evidence["candidate_passed"]
                         and evidence["input_sha256"]==row["input_sha256"]
                         and evidence["metrics"]["candidate_native_vs_js_v"]>1e-7)
                return {**row,"actual":"refused" if refused else "blocked",
                        "passed":bool(expected_refusal and refused),"returncode":call.returncode}
            report=json.loads((out/"report.json").read_text())
            evidence=report["sallen_precision"]["comparison"]
            actual_source=sha256((out/"Circuit.vult").read_bytes()).hexdigest()
            original_source=sha256(second_order_model(graph)[2].encode()).hexdigest()
            integrity=verify(out,path)
            valid=(integrity["integrity"]=="verified" and integrity["authenticity"]=="not_verified"
                   and summary["status"]=="passed" and report["status"]=="passed"
                   and summary["sallen_precision"]=="passed"
                   and report["sallen_precision"]["status"]=="passed"
                   and evidence["candidate_passed"]
                   and evidence["input_sha256"]==report["input_sha256"]==row["input_sha256"]
                   and evidence["candidate_source_sha256"]==report["measurement"]["source_sha256"]==actual_source
                   and evidence["original_source_sha256"]==original_source
                   and (out/"circuit.cir").read_text()==to_netlist(graph)
                   and evidence["candidate_wrapper"]["wrapper_passed"]
                   and evidence["metrics"]["candidate_native_vs_js_v"]<=1e-7
                   and evidence["metrics"]["candidate_js_vs_reference_v"]<=1e-10)
            return {**row,"actual":"published" if valid else "invalid_output",
                    "passed":bool(valid and not expected_refusal),"returncode":call.returncode,
                    "candidate_source_sha256":actual_source,"receipt_integrity":integrity["integrity"]}
        except (OSError,KeyError,ValueError,TypeError) as exc:
            return {**row,"actual":"blocked","passed":False,"reason":str(exc),
                    "returncode":call.returncode,"destination_exists":out.exists()}


def main():
    rows=[]
    for case,reverse in POPULATION:
        try:
            rows.append(evaluate(case,reverse))
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            rows.append({"name":case.name+("-reversed" if reverse else ""),
                         "actual":"blocked","passed":False,"reason":str(exc)})
    passed=all(row["passed"] for row in rows) and len(rows)==28
    report={"scope":"actual signed Sallen-Key CLI; frozen prior/holdout cases",
            "status":"passed" if passed else "incomplete","population":len(rows),
            "published":sum(r["actual"]=="published" for r in rows),
            "refused":sum(r["actual"]=="refused" for r in rows),"cases":rows}
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if passed else 1)


if __name__=="__main__":
    main()

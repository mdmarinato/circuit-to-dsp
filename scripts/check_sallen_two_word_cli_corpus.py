"""Replay the frozen high-Q two-word evidence through each explicit CLI form."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from scripts.check_mna_sallen_key import deck
from scripts.check_sallen_two_word import POPULATION,EXCLUDED
from scripts.verify_sallen_signed_receipt import verify

ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/"circuit2vult/circuit2vult.py"
EXPECTED={
    "direct":{"boundary_high_q_below","boundary_high_q_above","boundary_high_q_below-reversed",
              "high_q_trace_positive","high_q_trace_negative","high_q_trace_positive_farther"},
    "signed":{"mid_high_q","fast_high_q","fast_weak_damping","high_q_trace_positive",
              "high_q_trace_negative","high_q_trace_positive_farther","fast_damped_comparison"},
}


def evaluate(case,reverse,form):
    name=case.name+("-reversed" if reverse else "")
    data=deck(case,reverse=reverse)
    expected=name in EXPECTED[form]
    row={"name":name,"form":form,"input_sha256":sha256(data).hexdigest(),"expected":"published" if expected else "refused"}
    with TemporaryDirectory(prefix="c2d-two-word-cli-") as tmp:
        path,out=Path(tmp)/"owned.cir",Path(tmp)/"out";path.write_bytes(data)
        call=subprocess.run([sys.executable,str(CLI),str(path),"--sallen-two-word",form,"--out",str(out)],
                            cwd=ROOT,text=True,capture_output=True,timeout=120)
        try:
            summary=json.loads(call.stdout)
            if call.returncode:
                receipt=summary["sallen_two_word"]
                evidence=receipt["comparison"]
                refused=(not out.exists() and summary["status"]=="failed" and receipt["status"]=="failed"
                         and receipt["form"]==evidence["form"]==form and not evidence["candidate_passed"]
                         and evidence["input_sha256"]==row["input_sha256"])
                return {**row,"actual":"refused" if refused else "blocked","passed":bool(refused and not expected)}
            report=json.loads((out/"report.json").read_text())
            integrity=verify(out,path,two_word=form)
            valid=(summary["status"]=="passed" and summary["form"]==form
                   and report["sallen_two_word"]["form"]==form and integrity["integrity"]=="verified"
                   and integrity["input_sha256"]==row["input_sha256"])
            return {**row,"actual":"published" if valid else "invalid_output","passed":bool(valid and expected),
                    "candidate_source_sha256":integrity["candidate_source_sha256"],
                    "receipt_integrity":integrity["integrity"]}
        except (OSError,ValueError,KeyError,TypeError) as exc:
            return {**row,"actual":"blocked","passed":False,"reason":str(exc)}


def main():
    rows=[evaluate(case,reverse,form) for case,reverse in POPULATION for form in EXPECTED]
    result={"identity_schema":"input-source-v2",
            "scope":"explicit CLI high-Q forms, frozen prior/holdout pairs; excluded non-high-Q cases not counted",
            "excluded":len(EXCLUDED),"population":len(rows),"cases":rows,"status":"passed" if len(rows)==28 and all(x["passed"] for x in rows) else "incomplete",
            "published":sum(x["actual"]=="published" for x in rows),"refused":sum(x["actual"]=="refused" for x in rows)}
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="passed" else 1)


if __name__=="__main__":
    main()

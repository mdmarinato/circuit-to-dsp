"""Replay every byte-pinned example through three explicit MNA CLI profiles."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from scripts import check_mna_example_corpus as rc
from scripts import check_mna_rlc_corpus as rlc
from scripts.verify_mna_receipt import verify

ROOT=rc.ROOT
CLI=ROOT/"circuit2vult/circuit2vult.py"
FLAGS={"rc":"--mna-audit","rlc":"--mna-audit-rlc","rlc-kernel":"--mna-kernel-rlc"}
KERNEL=frozenset(("series_rlc.cir","series_rlc_band_pass.cir","series_rlc_high_pass.cir"))


def population(root=ROOT):
    source_bytes=rc.MANIFEST.read_bytes()
    base=rc.population(root,json.loads(source_bytes))
    overlay=rlc.population(root,json.loads(rlc.MANIFEST.read_text()),source_bytes)
    by_name={case["name"]:case for case,_ in overlay}
    if not KERNEL <= {c["name"] for c,_ in overlay if c["eligibility"]=="eligible"}:
        raise ValueError("Kernel subset drift from inductive manifest.")
    rows=[]
    for case,data in base:
        name=case["name"]
        for profile in FLAGS:
            if profile=="rc":
                selected=case["eligibility"]=="eligible"
                probes=case.get("probes",[])
            elif profile=="rlc":
                selected=by_name[name]["eligibility"]=="eligible"
                probes=by_name[name].get("probes",[])
            else:
                selected=name in KERNEL
                probes=by_name[name].get("probes",[])
            rows.append((name,data,profile,selected,probes))
    if len(rows)!=51 or sum(r[3] for r in rows)!=12:
        raise ValueError("Frozen selection population differs.")
    return rows


def expected_scope_refusal(profile,reason):
    if profile=="rc":
        return reason.startswith("Audit requires a bounded R/C graph:")
    if reason.startswith("RLC audit requires 1–2 storage elements"):
        return True
    return profile=="rlc-kernel" and reason in (
        "Use a single series path from IN to ground that passes through OUT.",
        "Series RLC export requires one fixed resistor, one inductor, and one capacitor.")


def evaluate(name,data,profile,selected,probes):
    row={"name":name,"profile":profile,"input_sha256":sha256(data).hexdigest(),
         "expected":"published" if selected else "refused"}
    with TemporaryDirectory(prefix="c2d-mna-cli-corpus-") as temp:
        p,out=Path(temp)/name,Path(temp)/"out";p.write_bytes(data)
        call=subprocess.run([sys.executable,str(CLI),str(p),FLAGS[profile],"--out",str(out)],
                            cwd=ROOT,text=True,capture_output=True,timeout=120)
        try:
            result=json.loads(call.stdout)
            if call.returncode:
                reason=result.get("reason","")
                valid_scope=expected_scope_refusal(profile,reason)
                diagnostic=(reason or result.get("mna_audit",{}).get("reason") or
                            result.get("mna_kernel",{}).get("reason") or result.get("status","unknown"))
                refused=(not out.exists() and result.get("status")=="unverified" and valid_scope)
                return {**row,"actual":"refused" if refused else "blocked","passed":bool(refused and not selected),
                        "reason":diagnostic}
            report=json.loads((out/"report.json").read_text())
            integrity=verify(out,p,profile=profile)
            good=(result["status"]==report["status"]=="passed" and integrity["integrity"]=="verified"
                  and integrity["input_sha256"]==row["input_sha256"]
                  and set(report["mna_audit"]["probes"])==set(probes))
            return {**row,"actual":"published" if good else "invalid_output","passed":bool(good and selected),
                    "probes":integrity["probes"],"candidate_source_sha256":integrity["source_sha256"],
                    "receipt_integrity":integrity["integrity"]}
        except (ValueError,OSError,KeyError,TypeError) as exc:
            return {**row,"actual":"blocked","passed":False,"reason":str(exc)}


def main():
    try:
        rows=[evaluate(*item) for item in population()]
        result={"identity_schema":"input-source-v2",
                "scope":"frozen repository examples, actual CLI and explicit verifier",
                "status":"passed" if len(rows)==51 and all(r["passed"] for r in rows) else "incomplete",
                "population":len(rows),"published":sum(r["actual"]=="published" for r in rows),
                "refused":sum(r["actual"]=="refused" for r in rows),"cases":rows}
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        result={"status":"blocked","reason":str(exc)}
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="passed" else 1)


if __name__=="__main__":
    main()

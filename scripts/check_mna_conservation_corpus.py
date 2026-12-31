"""Exercise independent complex-domain conservation on all prior eligible CLI selections."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from circuit2vult.automatic import convert
from scripts.check_mna_cli_bundle_corpus import population
from scripts.verify_mna_receipt import verify
from scripts.mna_conservation import conservation

OPTIONS={"rc":{"mna_audit":True},"rlc":{"mna_audit_rlc":True},"rlc-kernel":{"mna_kernel_rlc":True}}


def main():
    rows=[]
    for name,data,profile,selected,_ in population():
        if not selected:continue
        with TemporaryDirectory(prefix="c2d-mna-conservation-") as temp:
            p,out=Path(temp)/name,Path(temp)/"out";p.write_bytes(data)
            try:
                r=convert(p,out,**OPTIONS[profile])
                if r["status"]!="passed":raise ValueError("Original CLI gates did not pass.")
                verify(out,p,profile=profile)
                result=conservation(r["graph"],r["mna_audit"])
                rows.append({"name":name,"profile":profile,**result})
            except (ValueError,OSError,KeyError,TypeError) as exc:
                rows.append({"name":name,"profile":profile,"status":"blocked","reason":str(exc)})
    report={"scope":"prior eligible audited CLI selections only, conservation research",
            "population":len(rows),"status":"passed" if len(rows)==12 and all(r["status"]=="passed" for r in rows) else "incomplete","cases":rows}
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="passed" else 1)


if __name__=="__main__":
    main()

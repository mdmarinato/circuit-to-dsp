"""Compare frozen validation classifications and available source identities across runs."""
import argparse
import json
from pathlib import Path

from scripts.verify_sallen_signed_receipt import read_regular,unique_object,invalid_constant,require,check_hash

PROFILES={
    "variants":(16,("name","order"),("values","input_sha256","expected_guard","status")),
    "mna-cli":(51,("name","profile"),("expected","actual","passed")),
    "signed-cli":(28,("name",),("input_sha256","expected","actual","passed")),
    "two-word-cli":(28,("name","form"),("input_sha256","expected","actual","passed")),
}


def index(report,profile):
    population,keys,fields=PROFILES[profile]
    rows=report.get("cases") if type(report) is dict else None
    require(type(rows) is list and len(rows)==population and report.get("status")=="passed",
            "Corpus missing, incomplete or wrong denominator.")
    indexed={}
    for row in rows:
        require(type(row) is dict and all(type(row.get(k)) is str and row[k] for k in keys)
                and all(k in row for k in fields),"Corpus row identity is missing.")
        identity=tuple(row[k] for k in keys)
        require(identity not in indexed,"Duplicate corpus row identity.")
        if "input_sha256" in fields:require(check_hash(row["input_sha256"]),"Corpus input hash differs.")
        if profile=="variants":
            require(type(row["expected_guard"]) is bool and row["status"]==("guarded" if row["expected_guard"] else "passed"),
                    "Variant classification does not match original expectation.")
            if row["expected_guard"]:
                require(row.get("destination_exists") is False,"Guarded variant left a destination.")
            else:
                require(check_hash(row.get("candidate_source_sha256")) and check_hash(row.get("stimulus_sha256")),
                        "Variant source or stimulus hash missing.")
        else:
            require(row["expected"] in ("published","refused") and row["actual"]==row["expected"] and row["passed"] is True,
                    "Corpus publication/refusal expectation differs.")
            if profile=="mna-cli" and row["actual"]=="published":
                require(type(row.get("probes")) is int and row["probes"]>0,"Published MNA probe denominator missing.")
            if profile=="signed-cli" and row["actual"]=="published":
                require(row.get("receipt_integrity")=="verified" and check_hash(row.get("candidate_source_sha256")),
                        "Signed source or verification identity missing.")
        indexed[identity]=row
    if profile=="variants":
        require(report.get("population")==population and report.get("counts")=={
            "passed":sum(not r["expected_guard"] for r in rows),"guarded":sum(r["expected_guard"] for r in rows),
            "blocked":0,"rejected":0,"failed":0},"Variant aggregate differs.")
    else:
        require(report.get("population",population)==population and report.get("published")==sum(r["actual"]=="published" for r in rows)
                and report.get("refused")==sum(r["actual"]=="refused" for r in rows),"Corpus aggregate differs.")
    return indexed


def compare(baseline,current,*,profile):
    require(profile in PROFILES,"Unknown validation corpus profile.")
    a,b=index(baseline,profile),index(current,profile)
    require(a.keys()==b.keys() and baseline.get("scope")==current.get("scope"),"Corpus scope or member set differs.")
    if profile=="variants":
        require(baseline.get("limits")==current.get("limits") and baseline.get("stimulus")==current.get("stimulus"),"Corpus limits/stimulus differ.")
    if profile=="two-word-cli":
        require(baseline.get("excluded")==current.get("excluded"),"Excluded denominator differs.")
    fields=PROFILES[profile][2]
    source_matches=0
    for identity,old in a.items():
        new=b[identity]
        require(all(old[k]==new[k] for k in fields),f"Case classification or input differs: {identity}.")
        for k in ("candidate_source_sha256","stimulus_sha256","probes","receipt_integrity"):
            if k in old or k in new:
                require(k in old and k in new and old[k]==new[k],f"Recorded {k} differs: {identity}.")
                if k=="candidate_source_sha256":source_matches+=1
    return {"matched":True,"profile":profile,"cases":len(a),
            "input_hashes_compared":len(a) if "input_sha256" in fields else 0,
            "recorded_source_hashes_compared":source_matches,
            "scope":"classification and recorded identity comparison, not numerical remeasurement or authenticity"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline",type=Path)
    parser.add_argument("current",type=Path)
    parser.add_argument("--profile",choices=tuple(PROFILES),required=True)
    args=parser.parse_args()
    try:
        def read(path):
            return json.loads(read_regular(path,1024*1024),object_pairs_hook=unique_object,parse_constant=invalid_constant)
        print(json.dumps(compare(read(args.baseline),read(args.current),profile=args.profile)))
    except (ValueError,TypeError,KeyError,OSError) as exc:
        parser.exit(1,f"Corpus comparison failed: {exc}\n")


if __name__=="__main__":
    main()

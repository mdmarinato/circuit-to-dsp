"""Reconcile ordered Sallen-Key research reports, not exported product bundles."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from circuit2dsp.circuit_graph import to_netlist
from circuit2dsp.kicad_spice import read_uploaded_netlist
from circuit2dsp.sallen_precision import experimental_two_word_sallen_source
from circuit2dsp.second_order import second_order_model
from circuit2vult.validate import measured_ac_impulse
from scripts import check_sallen_two_word as frozen
from scripts import check_sallen_ordered_holdout as prospective
from scripts import check_sallen_product_migration as migration
from scripts.check_mna_reduction import NATIVE_VOLTAGE_ATOL
from scripts.check_mna_sallen_key import deck
from scripts.check_sallen_signed_export import two_word_scope
from scripts.verify_sallen_signed_receipt import (
    NUM_LIMITS,OTHER_METRICS,check_hash,numeric,require,verify_measurement,verify_native,
    read_regular,unique_object,invalid_constant,
)

SCOPES={"frozen":"bounded high-Q ordered two-word precision experiment; no CLI change",
        "prospective":"prospective ordered high-Q holdouts; no CLI changes"}


def digest(data):
    return sha256(data).hexdigest()


def verify_controls(rows):
    expected={"wrong_feedback":"unity-gain follower","near_static":"measurable tail",
              "rounding_boundary":"float32 coefficient rounding"}
    require(type(rows) is list and len(rows)==len(expected) and all(type(r) is dict for r in rows)
            and {r.get("name") for r in rows}==set(expected),"Research controls differ.")
    for row in rows:
        require(row.get("status")=="guarded" and row.get("destination_exists") is False
                and type(row.get("reason")) is str and expected[row["name"]] in row["reason"],
                "Research negative control differs.")


def verify_row(case,reverse,form,row,profile,guarded):
    data=deck(case,reverse=reverse)
    name=case.name+("-reversed" if reverse else "")
    partition="prospective_ordered" if profile=="prospective" else "holdout" if case in frozen.HOLDOUT else "prior"
    require(type(row) is dict and row.get("name")==name and row.get("form")==form
            and row.get("partition")==partition and row.get("input_sha256")==digest(data)
            and row.get("values")==list(case.literals),"Research case, form, partition or input differs.")
    graph=read_uploaded_netlist(data)
    two_word_scope(data,graph,form=form)
    old=second_order_model(graph)[2]
    # Refusals do not qualify a candidate. Re-run the original bounded
    # tail check for a claimed guard, once per fixture. No candidate runs.
    if row.get("status")=="original_guarded":
        baseline=row.get("baseline")
        require(type(baseline) is dict and baseline.get("status")=="guarded"
                and type(baseline.get("reason")) is str and "measurable tail" in baseline["reason"]
                and row.get("candidate_passed") is False
                and set(row)=={"name","form","partition","input_sha256","values","baseline","status","candidate_passed"},
                "Research original guard evidence differs.")
        key=digest(data)
        if key not in guarded:
            try:
                measured_ac_impulse(old)
            except ValueError as exc:
                require("measurable tail" in str(exc),"Rechecked original guard differs.")
            else:
                raise ValueError("Claimed original guard did not reproduce.")
            guarded.add(key)
        return False
    source=experimental_two_word_sallen_source(graph,form=form,ordered=True)
    source_hash=digest(source.encode())
    old_hash=digest(old.encode())
    require(row.get("status")=="passed" and row.get("candidate_passed") is True
            and row.get("ordinary_candidate_gate") is True and row.get("baseline")=={"status":"passed"}
            and row.get("candidate_source_sha256")==source_hash and row.get("original_source_sha256")==old_hash
            and row.get("stimulus_sha256")==digest(migration.migration_stimulus().astype("<f8").tobytes())
            and check_hash(row.get("candidate_js_sha256")),"Research source, stimulus or pass evidence differs.")
    measurement=row.get("candidate_measurement")
    verify_measurement(measurement,source_hash,digest(to_netlist(graph).encode()))
    require(row.get("candidate_js_sha256")==measurement["kernel_sha256"]
            and row.get("impulse_samples")==measurement["samples"],"Research AC compiler identity or length differs.")
    metrics=row.get("metrics")
    require(type(metrics) is dict and set(metrics)==set(NUM_LIMITS)|OTHER_METRICS
            and all(numeric(v) for v in metrics.values()) and all(metrics[k]<=v for k,v in NUM_LIMITS.items()),
            "Research numerical metrics missing or exceed limits.")
    # The research receipt has a maximum native proxy error rather than
    # the complex points. The absolute bound alone is sufficient here;
    # cases requiring the relative allowance must be independently replayed.
    require(metrics["candidate_native_vs_proxy_v_per_v"]<=NATIVE_VOLTAGE_ATOL,
            "Research native proxy maximum needs stronger evidence.")
    verify_native(row.get("old_native_identity"),row.get("original_wrapper"),row.get("original_context_bytes"))
    verify_native(row.get("candidate_native_identity"),row.get("candidate_wrapper"),row.get("candidate_context_bytes"))
    require(row["candidate_context_bytes"]==24 and row["original_context_bytes"]==8,
            "Research state-size evidence differs.")
    return True


def verify(report,*,profile,remeasure=False):
    require(profile in SCOPES,"Select an explicit ordered research population.")
    population=frozen.POPULATION if profile=="frozen" else prospective.POPULATION
    rows=report.get("cases") if type(report) is dict else None
    require(type(rows) is list and len(rows)==2*len(population)
            and report.get("scope")==SCOPES[profile],"Research fixed population or scope differs.")
    if profile=="frozen":
        require(report.get("prior_high_q_population")==len(frozen.RETAINED)
                and report.get("prior_excluded")==len(frozen.EXCLUDED)
                and report.get("excluded_names")==[c.name+("-reversed" if r else "") for c,r in frozen.EXCLUDED]
                and report.get("holdout_population")==len(frozen.HOLDOUT),"Research excluded population differs.")
    else:
        require(report.get("population")==len(population) and report.get("attempts")==len(rows),"Research holdout denominator differs.")
    guarded=set()
    passes=[verify_row(case,reverse,form,row,profile,guarded)
            for ((case,reverse),form),row in zip(((v,f) for v in population for f in ("direct","signed")),rows)]
    summaries=report.get("summaries")
    require(type(summaries) is dict and set(summaries)=={"direct","signed"},"Research form summaries differ.")
    for form in ("direct","signed"):
        summary=summaries[form]
        controls=summary.get("controls")
        verify_controls(controls)
        prefix="explicit ordered two-word " if profile=="frozen" else "prospective ordered "
        expected=migration.summarize([r for r in rows if r["form"]==form],controls,scope=prefix+form)
        expected.pop("cases")
        require(summary==expected,"Research aggregate summary differs.")
    require(summaries["direct"]["controls"]==summaries["signed"]["controls"],"Research control identities differ between forms.")
    statuses=[s["status"]=="passed" for s in summaries.values()]
    complete=any(statuses) if profile=="frozen" else all(statuses)
    require(report.get("status")==("passed" if complete else "incomplete"),"Research overall summary differs.")
    if remeasure:
        regenerated=frozen.run(ordered=True) if profile=="frozen" else prospective.run()
        require(regenerated==report,"Remeasured ordered research receipt differs.")
    return {"verified":True,"profile":profile,"attempts":len(rows),"qualified":sum(passes),
            "original_guarded":len(rows)-sum(passes),"remeasured":remeasure,"authenticity":"not_verified"}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    parser.add_argument("--profile",choices=tuple(SCOPES),required=True)
    parser.add_argument("--remeasure",action="store_true")
    args=parser.parse_args()
    try:
        report=json.loads(read_regular(args.report,2*1024*1024),object_pairs_hook=unique_object,parse_constant=invalid_constant)
        print(json.dumps(verify(report,profile=args.profile,remeasure=args.remeasure),allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as exc:
        parser.exit(1,f"Invalid ordered Sallen-Key research receipt: {exc}\n")


if __name__=="__main__":
    main()

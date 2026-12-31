"""Exact LM4808MX/NOPB factual datasheet/board pin evidence, no SPICE substitute."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_audiout_intake import pinned,export_xml
from scripts.check_len_audiout_topology import review
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field

PDF_SHA="fe6acbfc1860ff6c5478faa25d2c3e7475d1b8898b58f56f3044ea82fbe20e68"
PDF_URL="https://www.ti.com/lit/ds/symlink/lm4808.pdf"
INDEX_URL="https://www.ti.com/product/LM4808"
PINS={"1":"OUT_A","2":"IN_A_NEG","3":"IN_A_POS","4":"GND","5":"IN_B_POS","6":"IN_B_NEG","7":"OUT_B","8":"VDD"}


def pdf_identity(path):
    data=Path(path).read_bytes()
    if sha256(data).hexdigest()!=PDF_SHA:raise ValueError("Require exact reviewed LM4808 datasheet.")
    return data


def partitions(mapping):
    return sorted(sorted(k for k,v in mapping.items() if v==name) for name in set(mapping.values()))


def measure(directory,pdf,html):
    files=pinned(directory);xml,diag=export_xml(files)
    if diag:raise ValueError("Original export diagnostic.")
    ledger={v["ref"]:v for v in review(xml)["ledger"]}
    if ledger["U4"]["manufacturer_part"]!="LM4808MX/NOPB":raise ValueError("Exact part differs.")
    pdf_identity(pdf)
    text=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True,timeout=30)
    markers=["SNAS051D","REVISED MAY 2013","LM4808MX/NOPB","SOIC (D)","2.0V ≤ VDD ≤ 5.5V",
             "VIN = 0V, IO = 0A","1.2            3.0","67","70","5.5","3.5VPP"]
    if any(m not in text for m in markers):raise ValueError("Reviewed datasheet textual conditions differ.")
    source=ledger["U4"]["contacts"]
    board=_parse_native(files["Audiout.kicad_pcb"],"kicad_pcb")
    u,=[f for f in _children(board,"footprint") if _field(f,"Reference")=="U4"]
    rows={}
    for p in _children(u,"pad"):
        idx=_literal(p[1]);n,=_children(p,"net")
        rows.setdefault(idx,[]).append({"type":p[2],"shape":p[3],"net":_literal(n[2])})
    if set(rows)!=set(PINS) or any(len(v)!=2 or {w["type"] for w in v}!={"smd","thru_hole"} or len({w["net"] for w in v})!=1 for v in rows.values()):
        raise ValueError("Original breakout pad repeats differ.")
    nets={k:v[0]["net"] for k,v in rows.items()}
    if partitions(nets)!=partitions(source):raise ValueError("Source and board local pin grouping differs.")
    snapshot=Path(html).read_bytes()
    if b"LM4808" not in snapshot or b"ti.com" not in snapshot:raise ValueError("Require observed manufacturer index.")
    # Static product page artifact, not a proof that no model can exist.
    model_links=re.findall(rb'href="([^"]+\.(?:zip|cir|lib|mod|sp|ibs)(?:\?[^"]*)?)"',snapshot,re.I)
    return {"scope":"exact_lm4808_part_datasheet_and_local_numbered_breakout_evidence_only",
            "pdf_url":PDF_URL,"pdf_sha256":PDF_SHA,"datasheet_revision":"SNAS051D May 2013",
            "manufacturer_index_url":INDEX_URL,"manufacturer_index_sha256":sha256(snapshot).hexdigest(),
            "visible_static_candidate_model_links":len(model_links),"exact_vendor_model_retrieved":False,
            "exact_part":"LM4808MX/NOPB","package":"SOIC D0008A 8-pin",
            "manufacturer_pin_functions":PINS,"reviewed_diagram":"Figure 3 SOIC and VSSOP top view, page 2",
            "source_pin_nets":source,"board_footprint":_literal(u[1]),"board_numbered_pads":rows,
            "source_board_local_pin_partition_equal":True,
            "different_literal_pad_labels":sorted(k for k in PINS if nets[k]!=source[k]),
            "typical_application_observed_internal_output_resistance_path_ohm":20000,
            "operating_supply_range_v":[2.0,5.5],"absolute_supply_max_v":6.0,
            "electrical_table_conditions":{"supply_v":5,"temperature_c":25},
            "no_load_supply_current_ma":{"typical":1.2,"maximum":3.0},
            "open_loop_gain_db_typical_5k_load":67,"output_current_ma_typical_thdn_lt_0_1pct":70,
            "output_resistance_ohm_typical":0.1,"output_swing_v_typical_32ohm_0_1pct_thdn":[0.3,4.7],
            "output_power_mw_1khz_0_1pct_thdn":{"16ohm":{"typical":105},"32ohm":{"typical":70,"minimum":60}},
            "unity_gain_frequency_mhz_typical_5k_load":5.5,"slew_rate_v_per_us_typical":3,
            "channel_separation_db_typical_32ohm":75,"load_capacitance_pf_table_max":200,
            "actual_assembly_verified":False,"actual_headphone_drive_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--pdf",type=Path,required=True);p.add_argument("--index",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.pdf,a.index),indent=2,allow_nan=False))

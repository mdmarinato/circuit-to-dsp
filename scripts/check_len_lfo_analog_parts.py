"""Pinned maker datasheet/declared-pad comparison; no device model substitution.

Visual review of cited primary datasheet pages is recorded as factual pin and
mechanical evidence, not operating behavior or measured assembly. PDFs stay
outside the repository. The original anonymous electrical-pad refusal remains.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.native_hierarchy_source import _parse_native,_literal
from circuit2dsp.native_pcb_pair import _children,_field
from scripts.check_len_lfo_analog_intake import pinned
from scripts.check_len_lfo_analog_board import diagnostic_copy

DOCS={
 "alpha-rd901f.pdf":{"sha256":"0d6ee9b0be09a81f1a8e842924b9a50cc0c775f00b54e99221fb7f61af9cb084",
                    "url":"https://www.taiwanalpha.com/downloads?id=116&target=products","pages":[1,4]},
 "central-2n3904.pdf":{"sha256":"08e01d027b562a439cd4e82f8f445c645b7ce167755d55460dd93692fb00d1dc",
                    "url":"https://my.centralsemi.com/datasheets/2N3903.PDF","pages":[2]},
 "bourns-pv36.pdf":{"sha256":"d6eb727f7e5981248309057d3d6482b370e42c53ef89362a7ee100881f953981",
                    "url":"https://www.bourns.com/docs/product-datasheets/pv36.pdf","pages":[1,2,3]},
 "kingbright-wp710.pdf":{"sha256":"1f80fb5360ca723a14d08b1de0322e1f78f424c41c924e35969606594c5e3526",
                    "url":"https://www.kingbrightusa.com/images/catalog/SPEC/WP710A10QBD-D.pdf","pages":[1,2]},
}
LEDGER_SHA="e434aa3d04a16b425513baa3d28ac92a14f455b21e6acbf1f00cdcc7b4a4bedd"


def measure(directory):
    d=Path(directory);files=pinned(d)
    for name,item in DOCS.items():
        p=d/name
        if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=item["sha256"]:
            raise ValueError("Exact visually reviewed maker document differs: "+name)
    raw=(ROOT/"database/source-revision-audits/len-lfo-analog-topology-441.json").read_bytes()
    if sha256(raw).hexdigest()!=LEDGER_SHA:raise ValueError("Exact source ledger differs.")
    ledger={v["ref"]:v for v in json.loads(raw)["ledger"]}
    adjusted,_=diagnostic_copy(files["LFO-Analog.kicad_pcb"])
    board=_parse_native(adjusted,"kicad_pcb")
    selected={f"Q{i}" for i in range(1,5)}|{f"RV{i}" for i in range(1,5)}|{"D1","D2","SW1","SW2"}
    rows=[];anonymous=[]
    for fp in _children(board,"footprint"):
        ref=_field(fp,"Reference")
        if ref not in selected:continue
        contacts={}
        for pad in _children(fp,"pad"):
            pin=_literal(pad[1])
            if not pin:
                if ref not in ("RV3","RV4") or pad[2]!="thru_hole" or _children(pad,"net"):
                    raise ValueError("Unexpected anonymous selected pad.")
                at=_children(pad,"at")[0][1:3];drill=_children(pad,"drill")[0][1:]
                if at not in (["7.5","-2.3"],["7.5","7.3"]) or drill!=["oval","1.1","1.8"]:
                    raise ValueError("Exact anonymous position or drill differs.")
                anonymous.append({"reference":ref,"relative_at_mm":at,"drill":drill,"plated":True,"net_declared":False})
                continue
            (net,)=_children(pad,"net")
            if pin in contacts:raise ValueError("Unexpected duplicate selected pad.")
            contacts[pin]=_literal(net[2])
        if contacts!=ledger[ref]["contacts"]:raise ValueError("Numbered pad labels differ from source: "+ref)
        rows.append({"reference":ref,"manufacturer_part":ledger[ref]["manufacturer_part"],"numbered_pad_labels":contacts})
    if {v["reference"] for v in rows}!=selected or len(anonymous)!=4:
        raise ValueError("Selected original pad population differs.")
    return {"scope":"LFO_exact_datasheet_facts_and_selected_declared_pad_labels_only",
            "datasheets":DOCS,"ledger_sha256":LEDGER_SHA,"selected_numbered_pad_count":sum(len(v["numbered_pad_labels"]) for v in rows),
            "selected_pads":sorted(rows,key=lambda v:v["reference"]),"anonymous_pot_pads":anonymous,
            "original_anonymous_electrical_pad_refusal_retained":True,
            "datasheet_review":{
                "alpha_rate_pot":{"source_part":"RD901F-*","board_footprint_series":"RD901F-40-00D",
                 "electrical_terminals":[1,2,3],"wiper":2,"electrical_rows_spacing_mm":2.5,
                 "bracket_oval_holes_mm":[1.1,1.8],"bracket_row_offset_mm":7.5,"bracket_outer_width_mm":11.4,
                 "board_slot_center_spacing_mm":9.6,"source_specific_order_code_complete":False,
                 "geometry_consistent_with_bracket":True,"bracket_electrical_role_verified":False,
                 "rotation_resistance_curve_verified":False},
                "central_npn":{"part":"2N3904 PBFREE","document":"2N3903/2N3904 TO-92 R3",
                 "pin_functions":{"1":"emitter","2":"base","3":"collector"},
                 "source_link_manufacturer_mismatch":"schematic links onsemi data for Central part",
                 "exact_packaged_spice_model_obtained":False,"bare_die_or_other_package_substituted":False},
                "bourns_trim":{"part":"PV36W253C01B00","nominal_ohm":25000,"turns":25,
                 "pin_functions":{"1":"CCW","2":"wiper","3":"CW"},"wiper_position_verified":False},
                "kingbright_led":{"part":"WP710A10QBD/D","source_link_manufacturer_mismatch":"schematic links Lite-On data",
                 "cathode_flat_side":True,"typical_forward_v_at_20mA":3.3,"maximum_forward_v_at_20mA":4.0,
                 "actual_led_dynamic_model_obtained":False},
                "mountain_switch":{"part":"10TC410","original_link_fetch":"HTTP 503",
                 "maker_contact_diagram_obtained":False,"physical_switch_state_verified":False}},
            "source_certified":False,"copper_continuity_verified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    print(json.dumps(measure(a.directory),indent=2,allow_nan=False))

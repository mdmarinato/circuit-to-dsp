"""Whole-source omission ledger for the fixed-load six-follower approximation."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_buff_mult_tl074 import SOURCE_SHA,audit_signal_graph
from circuit2vult.kicad import parse_kicad_xml

LED_SHA="e76a674b2a250e80b18253ae57cb58bedd2bc67cdc4d8ad1202a2c9678a67c90"
BIAS={"R1","R6"};SERIES={"R3","R4","R5","R8","R9","R10"}
INDICATOR={"D1","D2","R2","R7"};CAPS={f"C{i}" for i in range(1,7)}
JACKS={f"J{i}" for i in range(1,9)}
EXPECTED={"A1","U1","U2","J9","J10","J11"}|BIAS|SERIES|INDICATOR|CAPS|JACKS


def role(ref,pin,net):
    if ref in BIAS:return "ideal_input_bias_in_scope"
    if ref in SERIES:return "fixed_load_fitted_signal_path"
    if ref in INDICATOR:return "indicator_branch_missing"
    if ref in CAPS:return "decoupling_missing"
    if ref=="J11":return "power_connector_missing"
    if ref in ("J9","J10"):return "physical_mating_unverified"
    if ref in JACKS:
        return "explicit_unconnected" if net.startswith("unconnected-") else "ideal_jack_contact_in_scope"
    if ref in ("U1","U2"):
        if pin in ("4","11"):return "package_power_missing"
        if pin in ("12","13","14"):return "indicator_branch_missing"
        if pin in tuple(map(str,range(1,12))):return "fitted_signal_path_single_channel_model"
    raise ValueError(f"Unclassified source contact: {ref}.{pin}")


def audit(xml,led_pdf):
    if sha256(led_pdf).hexdigest()!=LED_SHA:raise ValueError("Require the exact reviewed manufacturer LED datasheet.")
    counts=audit_signal_graph(xml);root=parse_kicad_xml(xml)
    parts={c.get("ref"):c for c in root.findall("components/comp")}
    if set(parts)!=EXPECTED:raise ValueError("Source population mismatch.")
    nets={ref:{} for ref in parts}
    for net in root.findall("nets/net"):
        for pin in net.findall("node"):
            nets[pin.get("ref")][pin.get("pin")]=net.get("name")
    ledger=[]
    for ref,c in sorted(parts.items()):
        declared={p.get("num") for p in c.findall("units/unit/pins/pin")}
        if declared!=set(nets[ref]):raise ValueError(f"Explicit source contact coverage differs: {ref}")
        fields={f.get("name"):f.text for f in c.findall("fields/field")}
        row={"ref":ref,"value":c.findtext("value"),"manufacturer":fields.get("Manufacturer"),
             "manufacturer_part":fields.get("ManufacturerPartNum"),
             "contacts":[{"pin":pin,"net":net,"scope":role(ref,pin,net)} for pin,net in sorted(nets[ref].items())]}
        if not declared:
            if ref!="A1":raise ValueError("Unexplained source component without pins.")
            row["scope"]="external_cable_symbol_excluded_from_board_not_modeled"
        if ref in ("D1","D2") and (row["manufacturer"]!="Kingbright" or row["manufacturer_part"]!="WP937GYW"):
            raise ValueError("Indicator manufacturer or part identity differs.")
        if ref in ("U1","U2") and (row["manufacturer"]!="Texas Instruments" or row["manufacturer_part"]!="TL074BCN"):
            raise ValueError("Package marking differs.")
        ledger.append(row)
    for ref,amp,res,bus in (("D1","U1","R2","1"),("D2","U2","R7","2")):
        output=f"LED-{bus}-1";feedback=f"LED-{bus}-2"
        if nets[ref]!={"1":feedback,"2":output} or nets[amp]["14"]!=output or nets[amp]["13"]!=feedback or nets[amp]["12"]!=f"IN-{bus}" or nets[res]!={"1":feedback,"2":"GND"} or parts[res].findtext("value")!="1K":
            raise ValueError("Indicator feedback topology differs.")
    totals={}
    for row in ledger:
        for c in row["contacts"]:totals[c["scope"]]=totals.get(c["scope"],0)+1
    if sum(totals.values())!=124 or len(ledger)!=32:
        raise ValueError("Source ledger did not account for all contacts.")
    return {"scope":"whole_source_population_and_indicator_boundary_only","source_sha256":SOURCE_SHA,
            "led_datasheet_sha256":LED_SHA,"counts":counts,"components":ledger,"contact_scope_counts":totals,
            "indicator_manufacturer_review":{"part":"WP937GYW","datasheet_url":"https://www.kingbrightusa.com/images/catalog/spec/wp937gyw.pdf",
              "page_1_reviewed_polarity":{"green":{"anode":2,"cathode":1},"yellow":{"anode":1,"cathode":2}},
              "page_2_forward_voltage_at_20mA":{"green_typ_v":2.2,"yellow_typ_v":2.1,"both_max_v":2.5},
              "ideal_feedback_assumption_only":{"input_abs_v":.15,"resistor_ohm":1000,"ideal_resistor_abs_current_a":.15/1000},
              "LED_SPICE_model_verified":False,"actual_current_or_light_output_verified":False},
            "physical_fidelity":"not_run","whole_circuit_DSP_qualified":False,"source_ledger_complete":True}


def check(schematic,datasheet):
    a,b=Path(schematic).read_bytes(),Path(datasheet).read_bytes()
    if sha256(a).hexdigest()!=SOURCE_SHA or sha256(b).hexdigest()!=LED_SHA:
        raise ValueError("Require exact original source and manufacturer datasheet bytes.")
    with TemporaryDirectory() as tmp:
        root=Path(tmp);(root/"original.kicad_sch").write_bytes(a)
        env=dict(os.environ)
        for key in ("XDG_CACHE_HOME","XDG_CONFIG_HOME","XDG_DATA_HOME"):
            p=root/key;p.mkdir();env[key]=str(p)
        proc=subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml",
                             "-o","original.xml","original.kicad_sch"],cwd=root,env=env,capture_output=True,check=True,timeout=60)
        if proc.stdout.strip() or proc.stderr.strip():raise ValueError("CAD export emitted messages.")
        return audit((root/"original.xml").read_bytes(),b)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--schematic",required=True,type=Path);p.add_argument("--datasheet",required=True,type=Path)
    a=p.parse_args();print(json.dumps(check(a.schematic,a.datasheet),indent=2,allow_nan=False))

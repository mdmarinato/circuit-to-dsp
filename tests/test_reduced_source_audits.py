"""Source inventory is not a certificate of a reduced behavioral projection."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from unittest import TestCase

from circuit2dsp.circuit_catalog import load_record, studio_records
from circuit2dsp.source_completeness import record_completeness

ROOT=Path(__file__).resolve().parents[1]


def audit(id):
    result=json.loads((ROOT/f"database/circuits/{id}/source-audit.json").read_text())
    for key in ("source","model"):
        asset=result[key]
        if sha256((ROOT/asset["path"]).read_bytes()).hexdigest()!=asset["sha256"]:
            raise ValueError("Audited source or model identity changed.")
    if result["status"]!="partial" or not result["unresolved"]:
        raise ValueError("A reduced model cannot silently be promoted.")
    if record_completeness(load_record(id),ROOT)!="partial":
        raise ValueError("Reduced catalog model must remain scoped.")
    return result


class ReducedSourceAuditTest(TestCase):
    def test_matched_pair_source_inventory_not_whole_graph(self):
        d=audit("differential-drive")
        text=(ROOT/d["source"]["path"]).read_text()
        rows=[s.split()[0] for s in text.splitlines()[1:] if s.strip()]
        self.assertEqual(set(r for r in rows if not r.startswith(".")),set(d["source_element_inventory"]))
        self.assertEqual(len([r for r in rows if not r.startswith(".")]),10)
        self.assertEqual(set(r for r in rows if r.startswith(".")),set(d["source_directives"]))
        self.assertIn("BF=1e6",text)
        self.assertIn("val alpha = if beta > 0.0", (ROOT/d["model"]["path"]).read_text())

    def test_oscillator_source_record_inventory_and_preserved_initial_token(self):
        d=audit("relaxation-oscillator")
        text=subprocess.check_output(["node","-e","const f=require('fs'),lz=require('lz-string');process.stdout.write(lz.decompressFromEncodedURIComponent(f.readFileSync(process.argv[1],'utf8').trim()))",d["source"]["path"]],cwd=ROOT)
        self.assertEqual(sha256(text).hexdigest(),d["source"]["decoded_sha256"])
        rows=[row.split() for row in text.decode().splitlines() if row.strip()]
        self.assertEqual(dict(Counter(row[0] for row in rows)),d["decoded_record_inventory"])
        facts=d["observed_parameters"]
        self.assertEqual(sorted(int(row[6]) for row in rows if row[0]=="r"),facts["resistor_values_ohm"])
        cap=next(row for row in rows if row[0]=="c")
        self.assertEqual(float(cap[6]),facts["capacitor_value_f"])
        self.assertEqual(cap[7],facts["capacitor_initial_voltage_token"])
        pot=next(row for row in rows if row[0]=="174")
        self.assertEqual(int(pot[6]),facts["potentiometer_value_ohm"])
        self.assertEqual(pot[7],facts["potentiometer_position_token"])
        self.assertEqual(sum(row[0]=="a" for row in rows),facts["opamp_count"])

    def test_all_current_catalog_scopes_accounted_for(self):
        counts=Counter(row["source_completeness"] for row in studio_records())
        self.assertEqual(counts,{"source_graph_verified":11,"partial":11})

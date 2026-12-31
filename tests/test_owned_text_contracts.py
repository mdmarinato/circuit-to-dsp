"""Exact original authored ideal text sources, not a physical CAD claim."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from circuit2dsp.circuit_catalog import load_record
from circuit2dsp.owned_text_contracts import OWNED_TEXT, verify_owned_text, verify_owned_text_record
from circuit2vult.automatic import convert

ROOT=Path(__file__).resolve().parents[1]


class CompleteTextSources(TestCase):
    def test_complete_graph_and_strict_actual_export(self):
        components=terminals=0
        with TemporaryDirectory() as tmp:
            for id,(name,digest,_) in OWNED_TEXT.items():
                with self.subTest(id=id):
                    record=load_record(id)
                    self.assertEqual(verify_owned_text_record(record,ROOT),"source_graph_verified")
                    source=ROOT/name
                    graph=verify_owned_text(id,source.read_bytes())
                    count=sum(len(p["pins"]) for p in graph["components"])
                    components+=len(graph["components"])
                    terminals+=count
                    report=convert(source,Path(tmp)/id,require_complete_source=True)
                    receipt=report["source_completeness"]
                    self.assertEqual(report["status"],"passed")
                    self.assertEqual(receipt["status"],"source_graph_verified")
                    self.assertEqual(receipt["source_kind"],"authored-text")
                    self.assertEqual(receipt["input_sha256"],digest)
                    self.assertEqual(receipt["source_defined_terminals"],count)
                    self.assertEqual(receipt["physical_fidelity"],"not_run")
        self.assertEqual((components,terminals),(19,38))

    def test_byte_identity_and_missing_or_changed_catalog_components(self):
        for id,(name,_,_) in OWNED_TEXT.items():
            original=(ROOT/name).read_bytes()
            with self.subTest(id=id), self.assertRaises(ValueError):
                verify_owned_text(id,original+b"\n")
            record=load_record(id)
            bad=deepcopy(record)
            lines=bad["studio"]["netlist"].splitlines()
            bad["studio"]["netlist"]="\n".join(lines[:-2]+[".end"])
            with self.subTest(id=id,case="missing"),self.assertRaises(ValueError):
                verify_owned_text_record(bad,ROOT)
            bad=deepcopy(record)
            fields=lines[1].split()
            fields[1],fields[2]=fields[2],fields[1]
            lines[1]=" ".join(fields)
            bad["studio"]["netlist"]="\n".join(lines)
            with self.subTest(id=id,case="ordered terminals"), self.assertRaises(ValueError):
                verify_owned_text_record(bad,ROOT)

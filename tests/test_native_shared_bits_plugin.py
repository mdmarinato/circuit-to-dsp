"""Frozen bit-exact shared diagnostic ABI policy and numeric gate controls."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from scripts import build_native_shared_bits_plugin as builder
from scripts import build_native_shared_plugin as legacy
from scripts import check_native_shared_bits_plugin as study
from scripts import check_native_shared_bits_policy as shared_bits
from scripts import check_native_polyphase_host as native


class SharedBitsPluginTests(unittest.TestCase):
    def test_exact_frozen_sources_and_only_instrumentation_removed(self):
        names=set()
        for selection in builder.SELECTIONS:
            case,source,host,identity,name=builder.owned_sources(selection)
            raw=shared_bits.shared_bit_harness(selection[1]//48000,len(case.outputs),"policy")
            expected=(raw.split("int main(){",1)[0].replace("static size_t calls=0;\n","")
                 .replace("      ++calls;\n","").replace(", std::array<double,N>& preout","")
                 .replace("    preout=out;\n",""))
            self.assertEqual(host,expected)
            self.assertIn("if(c==0) adjusted_output-=output_residual[c];",host)
            self.assertNotIn("preout",host)
            self.assertNotIn("++calls",host)
            names.add(name)
            self.assertEqual(len(identity),64)
        self.assertEqual(len(names),3)
        with self.assertRaisesRegex(ValueError,"frozen"):
            builder.owned_sources(("rc:0",384000,"ordinary"))
        self.assertTrue(names.isdisjoint({legacy.owned_sources(s)[-1] for s in legacy.SELECTIONS}))

    def test_receipt_scope_and_artifact_mutation(self):
        selection=builder.SELECTIONS[0]
        case,source,host,identity,name=builder.owned_sources(selection)
        with TemporaryDirectory() as d:
            folder=Path(d);data={"Circuit.vult":source.encode(),"Host.hpp":host.encode(),
                f"bin/{name}.clap":b"owned",f"bin/{name}.vst3/x/{name}.so":b"owned2"}
            for rel,value in data.items():
                p=folder/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(value)
            receipt={"scope":"shared diagnostic only","selection":list(selection),"output_order":list(case.outputs),
                     "identity":identity,"name":name,"dpf_revision":builder.DPF_REV,"wrapper_schema":builder.SCHEMA,
                     "files":{k:sha256(v).hexdigest() for k,v in data.items()}}
            result=builder.validate(selection,folder,receipt)
            self.assertEqual(set(result),{"clap","vst3"})
            wrong={**receipt,"wrapper_schema":legacy.SCHEMA}
            with self.assertRaises(ValueError):builder.validate(selection,folder,wrong)
            result["clap"].write_bytes(b"mutated")
            with self.assertRaisesRegex(ValueError,"artifact differs"):
                builder.validate(selection,folder,receipt)

    def test_native_and_stable_gate_without_reinterpretation(self):
        case,*_=builder.owned_sources(builder.SELECTIONS[0])
        x=np.zeros(64);refs={k:x for k in ("C","S","J")}
        r=study.numerical(x,refs,"nonimpulse",case,"C",192000,"ordinary",None,None)
        self.assertTrue(study.gate(r,"diagnostic"))
        bad=x.copy();bad[0]=2*native.NATIVE_WAVEFORM_V
        r=study.numerical(bad,refs,"nonimpulse",case,"C",192000,"ordinary",None,None)
        self.assertFalse(study.gate(r,"diagnostic"))
        refs["J"]=bad
        r=study.numerical(x,refs,"nonimpulse",case,"C",192000,"ordinary",None,None)
        self.assertTrue(study.gate(r,"diagnostic"))
        self.assertFalse(study.gate(r,"original"))

    def test_frozen_prior_hash(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"Frozen report hash"):
                study.prior_map(p,p,p,p,p,p,p)

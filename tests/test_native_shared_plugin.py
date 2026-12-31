"""Shared diagnostic plugin source ownership and fan-out gate tests."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from scripts import build_native_shared_plugin as builder
from scripts import check_native_shared_plugin as study
from scripts import check_native_shared_observations as shared
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_native_polyphase_host as native


class SharedPluginTests(unittest.TestCase):
    def test_exact_shared_source_and_no_global_counter_in_plugin(self):
        names=set()
        for selection in builder.SELECTIONS:
            case,source,host,identity,name=builder.owned_sources(selection)
            standalone=shared.shared_harness(selection[1]//48000,len(case.outputs))
            self.assertEqual(source,shared.shared_source(case,selection[1]))
            self.assertEqual(host,standalone.split("int main(){",1)[0].replace("static size_t calls=0;\n","").replace("      ++calls;\n",""))
            self.assertNotIn("++calls",host);self.assertNotIn("static size_t calls",host)
            self.assertEqual(len(identity),64);names.add(name)
        self.assertEqual(len(names),2)
        with self.assertRaisesRegex(ValueError,"frozen"):
            builder.owned_sources(("rc:1",192000))

    def test_owned_receipt_rejects_changed_module(self):
        selection=builder.SELECTIONS[0]
        case,source,host,identity,name=builder.owned_sources(selection)
        with TemporaryDirectory() as t:
            folder=Path(t)
            files={"Circuit.vult":source.encode(),"Host.hpp":host.encode(),
                   f"bin/{name}.clap":b"dummy",f"bin/{name}.vst3/contents/{name}.so":b"dummy2"}
            for rel,data in files.items():
                p=folder/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            receipt={"identity":identity,"selection":list(selection),"name":name,"scope":"shared diagnostic only",
                     "output_order":list(case.outputs),"wrapper_schema":builder.SCHEMA,"dpf_revision":builder.DPF_REV,
                     "files":{k:sha256(v).hexdigest() for k,v in files.items()}}
            found=builder.validate(selection,folder,receipt)
            self.assertEqual(set(found),{"clap","vst3"})
            found["vst3"].write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"artifact differs"):
                builder.validate(selection,folder,receipt)

    def test_numeric_waveform_negative(self):
        case=next(c for c in rates.population() if c.name=="rc:0")
        x=np.zeros(64)
        self.assertTrue(study.numerical(x,x,"nonimpulse",case,"C",192000,None,None)["qualified"])
        y=x.copy();y[0]=2*native.NATIVE_WAVEFORM_V
        self.assertFalse(study.numerical(y,x,"nonimpulse",case,"C",192000,None,None)["qualified"])

    def test_frozen_shared_report_hash_guard(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"bad.json";p.write_text("{}")
            with self.assertRaisesRegex(ValueError,"exact checkpoint 129"):
                study.prior_map(p)

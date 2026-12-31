"""Fail-closed checks for the diagnostic ABI matrix, independent of an SDK build."""
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from scripts import build_native_diagnostic_plugin as builder
from scripts import check_native_diagnostic_plugin as study
from scripts import check_native_quantization_feedback as feedback
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates


class NativeDiagnosticPluginTests(unittest.TestCase):
    def test_all_frozen_selections_and_exact_shared_host(self):
        self.assertEqual(len(builder.SELECTIONS),5)
        self.assertEqual({r[2] for r in builder.SELECTIONS},{48000,96000,192000,384000})
        self.assertEqual([r[-1] for r in builder.SELECTIONS],[1,1,1,1,2])
        names=set()
        for selection in builder.SELECTIONS:
            source,host,identity,name=builder.owned_sources(selection)
            family,output,rate,mode,_=selection
            case=next(c for c in rates.population() if c.family==family and c.draw==0)
            self.assertEqual(source,feedback.shaped_source(case,output,rate,mode,"all"))
            self.assertEqual(host,feedback.host_harness(rate//48000,"all").split("int main(",1)[0])
            self.assertTrue(name.startswith("C2Diag"))
            self.assertEqual(len(identity),64)
            names.add(name)
        self.assertEqual(len(names),5)
        with self.assertRaisesRegex(ValueError,"preregistered"):
            builder.owned_sources(("rc","C",44100,"ordinary",1))

    def test_stereo_silence_and_swap_are_distinct_exact_lanes(self):
        x=study.stimuli(2)
        self.assertEqual(len(x),7)
        self.assertTrue(np.all(x["silent_left"][0]==0))
        self.assertTrue(np.all(x["silent_right"][1]==0))
        np.testing.assert_array_equal(x["swapped"],x["nonimpulse"][::-1])
        self.assertFalse(np.array_equal(x["nonimpulse"][0],x["nonimpulse"][1]))
        self.assertEqual(study.float_bytes(np.array([0.],dtype="<f4")),b"\x00"*4)
        self.assertNotEqual(study.float_bytes(np.array([-0.],dtype="<f4")),b"\x00"*4)

    def test_receipt_mismatch_refuses_before_loading(self):
        selection=builder.SELECTIONS[0]
        source,host,identity,name=builder.owned_sources(selection)
        with TemporaryDirectory() as t:
            folder=Path(t)
            build={"Circuit.vult":source.encode(),"Host.hpp":host.encode(),
                   f"bin/{name}.clap":b"dummy-clap",f"bin/{name}.vst3/Contents/x86_64-linux/{name}.so":b"dummy-vst3"}
            for rel,data in build.items():
                p=folder/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            receipt={"selection":list(selection),"identity":identity,"name":name,"scope":"diagnostic only",
                     "wrapper_schema":builder.WRAPPER_SCHEMA,"dpf_revision":builder.DPF_REV,
                     "files":{p:study.digest(v) for p,v in build.items()}}
            result=study.validate_owned_receipt(selection,folder,receipt)
            self.assertEqual(set(result),{"clap","vst3"})
            result["clap"].write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"hash mismatch"):
                study.validate_owned_receipt(selection,folder,receipt)

    def test_host_diagnostics_and_incomplete_frame_refuse(self):
        x=np.array([[.1,.2]],dtype="<f4")
        good=subprocess.CompletedProcess([],0,study.float_bytes(x),b"cost 1 2 100\n")
        with patch.object(study.subprocess,"run",return_value=good):
            y,cost=study.read_host_result("host","module",x,48000,1,False,0,"fresh")
        self.assertEqual(study.float_bytes(y),study.float_bytes(x))
        self.assertEqual(cost["frames"],2)
        for bad in (subprocess.CompletedProcess([],0,good.stdout,b"assertion failure\ncost 1 2 100\n"),
                    subprocess.CompletedProcess([],0,b"",good.stderr),
                    subprocess.CompletedProcess([],0,good.stdout,b"cost 1 1 100\n")):
            with patch.object(study.subprocess,"run",return_value=bad):
                with self.assertRaises(ValueError):
                    study.read_host_result("host","module",x,48000,1,False,0,"fresh")

    def test_numeric_waveform_and_silent_channel_gate(self):
        case=next(c for c in rates.population() if c.family=="rc" and c.draw==0)
        js=np.zeros((2,16))
        good=study.numeric_metrics(js,js,"silent_left",case,"C",1,"ordinary")
        self.assertTrue(good["pass"])
        bad=js.copy();bad[0,0]=native.NATIVE_WAVEFORM_V/10
        row=study.numeric_metrics(bad,js,"silent_left",case,"C",1,"ordinary")
        self.assertTrue(row["waveform_ok"])
        self.assertFalse(row["silent_channel_zero"])
        self.assertFalse(row["pass"])
        bad[0,0]=2*native.NATIVE_WAVEFORM_V
        self.assertFalse(study.numeric_metrics(bad,js,"nonimpulse",case,"C",1,"ordinary")["pass"])

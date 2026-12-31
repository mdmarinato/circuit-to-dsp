"""Bound actual emulated idle observations and falsifiable frame parser."""
from hashlib import sha256
import json
from unittest import TestCase
from scripts.check_len_envelope2_avr_idle import ROOT, PATTERN, ELF_SHA, LIB_SHA, parse


class LenEnvelope2AVRIdleTests(TestCase):
    def test_bound_receipt(self):
        raw = (ROOT / "database/source-revision-audits/len-envelope2-avr-idle-500.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "7ef30ee55d0dbbd0988a486ab6dcb1fbab88f8bf8982968a7800c34becef90b6")
        r = json.loads(raw)
        self.assertEqual(r["exact_ELF_sha256"], ELF_SHA)
        self.assertEqual(r["simavr_library_sha256"], LIB_SHA)
        self.assertEqual(r["harness_source_sha256"], sha256((ROOT / "scripts/len_envelope2_avr_idle_probe.c").read_bytes()).hexdigest())
        o = r["observations"]
        self.assertEqual(o["complete_ISR_frames"], 1991)
        self.assertEqual(o["SPI_bytes"], 7964)
        self.assertEqual(o["observed_idle_words"], ["0x9000", "0x1000"])
        self.assertEqual(o["observed_mean_pending_interval_cycles"], 800)
        self.assertEqual(o["pending_to_running_cycles_min_max"], [0,100])
        self.assertEqual(o["startup_pending_cycles"], [3246])
        self.assertTrue(r["repeat_exact"])
        for k in ("actual_physical_SCK_edges_measured", "active_ADSR_comparison_verified",
                  "author_binary_identity_verified", "whole_circuit_DSP_qualified"):
            self.assertFalse(r[k])
        self.assertEqual(r["physical_fidelity"], "not_run")

    def test_trace_controls(self):
        lines = ["pending,100,1,0"]
        for t in (800,1600,2400):
            lines.extend([f"pending,{t},1,4", f"running,{t},1,4"])
            lines.extend(f"{name},{t+i+1},{value},1" for i,(name,value) in enumerate(PATTERN))
            lines.append(f"running,{t+260},0,4")
        lines.append("registers,1600000,80,1,0,9,799")
        raw = ("\n".join(lines)+"\n").encode()
        self.assertEqual(parse(raw)["complete_ISR_frames"],3)
        for control in (raw.replace(b",144,1",b",16,1",1),
                        raw.replace(b",799\n",b",399\n"),
                        raw.replace(b"spi,803,144,1",b"spi,803,144,5"),
                        raw.replace(b"running,2660,0,4\n",b"")):
            with self.assertRaises(ValueError):
                parse(control)

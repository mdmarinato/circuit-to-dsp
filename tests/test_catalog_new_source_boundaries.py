"""Ensure new source-backed catalog cases do not acquire playback by evidence alone."""
import json
from pathlib import Path
from urllib.parse import unquote,urlsplit
from unittest import TestCase
from scripts.build_source_catalog_page import ROOT,TARGET,SCOPED_PAGES

CASES={
 "len-popp-wavefolder-v1":("len-wavefolder-v1-intake-579.json",("len-wavefolder-v1-board-580.json","len-wavefolder-v1-drc-581.json","len-wavefolder-v1-drc-attribution-582.json","len-wavefolder-v1-topology-583.json","len-wavefolder-v1-bjt-evidence-584.json","len-wavefolder-v1-input-585.json","len-wavefolder-v1-collector-dc-586.json","len-wavefolder-v1-interstage-587.json","len-wavefolder-v1-output-588.json","len-wavefolder-v1-normals-589.json","len-wavefolder-v1-emitter-590.json",)),
 "len-popp-digilfo":("len-digilfo-intake-563.json",("len-digilfo-literal-pins-564.json","len-digilfo-wire-graph-565.json","len-digilfo-board-partition-566.json","len-digilfo-table-generator-567.json","len-digilfo-avr-build-568.json","len-digilfo-avr-frames-569.json","len-digilfo-avr-words-570.json","len-digilfo-avr-rollover-571.json","len-digilfo-avr-dynamic-572.json","len-digilfo-analog-topology-573.json","len-digilfo-dac-codes-574.json","len-digilfo-output-dc-575.json","len-digilfo-output-ac-576.json","len-digilfo-dac-to-output-577.json",)),
 "len-popp-fx":("len-fx-intake-549.json",("len-fx-board-partition-550.json","len-fx-drc-551.json","len-fx-drc-attribution-552.json","len-fx-topology-553.json","len-fx-regulator-evidence-554.json","len-fx-wet-dc-555.json","len-fx-wet-ac-556.json","len-fx-input-ac-557.json","len-fx-mix-ideal-558.json","len-fx-mix-tl074-559.json","len-fx-controls-560.json","len-fx-tap-boundary-561.json",)),
 "len-popp-noise-sh":("len-noise-sh-intake-533.json",("len-noise-sh-literal-pins-534.json","len-noise-sh-wire-graph-535.json","len-noise-sh-board-partition-536.json","len-noise-sh-forced-signal-538.json","len-noise-sh-tl072-signal-539.json","len-noise-sh-header-boundary-540.json","len-noise-sh-slew-541.json","len-noise-sh-tl074-slew-542.json","len-noise-sh-j309-543.json","len-noise-sh-j309-acquire-544.json","len-noise-sh-j309-hold-545.json","len-noise-sh-j309-base-deps-546.json","len-noise-sh-timer-rc-547.json")),
 "len-popp-vcf4p":("len-vcf4p-intake-519.json",("len-vcf4p-drc-520.json","len-vcf4p-topology-521.json","len-vcf4p-parts-522.json","len-vcf4p-board-partition-523.json","len-vcf4p-drc-attribution-524.json","len-vcf4p-output-525.json","len-vcf4p-input-bias-526.json","len-vcf4p-passive-cells-527.json","len-vcf4p-control-528.json","len-vcf4p-ideal-gm-529.json","len-vcf4p-ideal-q-530.json","len-vcf4p-r31-history-532.json")),
 "len-popp-vco2131":("len-vco2131-intake-508.json",("len-vco2131-drc-509.json","len-vco2131-topology-510.json","len-vco2131-parts-511.json","len-vco2131-board-partition-512.json","len-vco2131-drc-attribution-513.json","len-vco2131-output-dc-514.json","len-vco2131-output-ac-515.json","len-vco2131-pitch-current-516.json","len-vco2131-vendor-availability-517.json")),
 "len-popp-dual-analog-lfo":("len-lfo-analog-intake-438.json",("len-lfo-analog-core-449.json",)),
 "len-popp-envelope2":("len-envelope2-intake-450.json",("len-envelope2-core-reference-456.json","len-envelope2-code-to-output-464.json","len-envelope2-avr-build-499.json","len-envelope2-avr-idle-500.json","len-envelope2-avr-mux-501.json","len-envelope2-avr-active-502.json","len-envelope2-avr-holdout-503.json","len-envelope2-avr-deadline-504.json","len-envelope2-avr-dynamic-505.json","len-envelope2-avr-to-output-506.json")),
 "len-popp-vcf-sv":("len-vcf-sv-intake-466.json",("len-vcf-sv-board-partition-477.json","len-vcf-sv-drc-attribution-478.json")),
 "len-popp-vca4":("len-vca4-intake-481.json",("len-vca4-output-normals-486.json","len-vca4-board-partition-491.json","len-vca4-output-transient-496.json","len-vca4-nominal-boundary-bridge-497.json")),
}
class NewSourceBoundaryTests(TestCase):
    def test_new_source_assets_link_exact_original_receipts(self):
        registry=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        cases={v["id"]:v for v in registry["cases"]}
        self.assertGreaterEqual(len(cases),40)
        for key,(intake,evidence) in CASES.items():
            case=cases[key];self.assertEqual(case["state"],"observed_blocked")
            self.assertNotIn(key,SCOPED_PAGES)
            root=ROOT/"database/source-revision-audits"
            original=json.loads((root/intake).read_text())
            for asset in case["assets"]:
                url=unquote(urlsplit(asset["url"]).path)
                relative=url.split("/modules/",1)[1].split("/",1)[1]
                self.assertEqual(asset["sha256"],original["source_sha256"][relative],(key,relative))
                self.assertIn(original["source_revision"],url)
            for name in (intake,*evidence):
                self.assertIn("database/source-revision-audits/"+name,case["repo_evidence"])
                r=json.loads((root/name).read_text())
                self.assertFalse(r["whole_circuit_DSP_qualified"])
                self.assertEqual(r["physical_fidelity"],"not_run")
            card=TARGET.read_text().split(f'id="case-{key}"',1)[1].split("</details>",1)[0]
            self.assertIn('data-state="observed_blocked"',card)
            self.assertNotIn('class="scoped-reference"',card)
            for name in evidence:self.assertIn(name,card)
        envelope=cases["len-popp-envelope2"]
        self.assertIn("historical AVR reconstruction",envelope["observed"])
        self.assertIn("868-cycle",envelope["observed"])
        self.assertIn("physical",envelope["next_gate"])
        self.assertNotIn("no AVR compile/emulation",envelope["observed"])
        osc=cases["len-popp-vco2131"]
        self.assertIn("40/60 kHz",osc["observed"])
        self.assertIn("encrypted",osc["observed"])
        self.assertIn("J4.S",osc["observed"])
        self.assertIn("measured",osc["next_gate"])
        f=cases["len-popp-vcf4p"]
        self.assertIn("no explicit DC return",f["observed"])
        self.assertIn("nine conditional unstable cases",f["observed"])
        self.assertIn("physical",f["next_gate"])

        noise=cases["len-popp-noise-sh"]
        self.assertIn("75/78",noise["observed"])
        self.assertIn("J9.10",noise["observed"])
        self.assertIn("zero components",noise["observed"])
        self.assertIn("external",noise["next_gate"])
        self.assertIn("162 high-frequency phase refusals",noise["observed"])
        self.assertIn("46 slew refusals",noise["observed"])
        self.assertIn("conditional",noise["observed"])
        self.assertIn("physical",noise["next_gate"])
        fx=cases["len-popp-fx"]
        self.assertIn("ABE-01",fx["observed"])
        self.assertIn("no internal DSP implementation",fx["observed"])
        self.assertIn("MC7805ACTG",fx["observed"])
        self.assertIn("25 common-mode refusals",fx["observed"])
        self.assertIn("136",fx["observed"])
        self.assertIn("physical",fx["next_gate"])

        digi=cases["len-popp-digilfo"]
        self.assertIn("C?",digi["observed"])
        self.assertIn("zero components",digi["observed"])
        self.assertIn("firmware",digi["next_gate"])
        self.assertIn("157446",digi["observed"])
        self.assertIn("1440",digi["observed"])
        self.assertIn("117 wideband refusals",digi["observed"])
        self.assertIn("physical",digi["next_gate"])

        v1=cases["len-popp-wavefolder-v1"]
        self.assertIn("V2",v1["observed"])
        self.assertIn("Anonymous electrical board pad",v1["observed"])
        self.assertIn("64 high-frequency AC refusals",v1["observed"])
        self.assertIn("432 conditional",v1["observed"])
        self.assertIn("physical",v1["next_gate"])

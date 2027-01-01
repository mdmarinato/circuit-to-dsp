"""Verify immutable source receipts and actual isolated static Vult factories."""
import json
import subprocess
from unittest import TestCase
from scripts.build_ideal_balanced_coupling_kernels import ROOT, TARGET, RECEIPTS, build, verify_receipt


class IdealBalancedCouplingKernelsTest(TestCase):
    def test_reproducible_bank(self):
        self.assertEqual(TARGET.read_text(), build())
        self.assertEqual(build(), build())

    def test_receipt_mutation(self):
        for name, (digest, loads) in RECEIPTS.items():
            raw = (ROOT / f"database/source-revision-audits/ideal-balanced-coupling-{name}.json").read_bytes()
            self.assertEqual(verify_receipt(raw, digest, loads), loads)
            with self.assertRaises(ValueError):
                verify_receipt(raw + b" ", digest, loads)

    def test_actual_factories(self):
        script = r"""
require(process.argv[1]);
const assert = require('node:assert/strict');
const bank = globalThis.idealBalancedCouplingKernels;
assert(Object.isFrozen(bank));
assert.deepEqual(bank.map(x=>x.loadOhm),[600,2000,10000,100000]);
assert.deepEqual(bank.map(x=>x.holdoutQualified),[false,true,false,true]);
for (const k of bank) {
  assert(Object.isFrozen(k));
  assert.equal(k.rateHz,48000);
  const a=k.create(), b=k.create();
  assert.notEqual(a,b);
  const ca=a.Circuit_route_init(),cb=b.Circuit_route_init();
  for (const x of [0,.05,-.04,0,.01,0]) {
    a.Circuit_route(ca,x);b.Circuit_route(cb,x);
    const p=a.Circuit_route_ret_0(ca), n=a.Circuit_route_ret_1(ca);
    assert(Number.isFinite(p)&&Number.isFinite(n)&&p===-n);
    assert.equal(p,b.Circuit_route_ret_0(cb));
  }
  const independent=a.Circuit_route_init();
  a.Circuit_route(independent,0);
  assert(a.Circuit_route_ret_0(independent)===0);
}
console.log(JSON.stringify(bank.map(x=>[x.loadOhm,x.sourceSha256])));
"""
        actual = json.loads(subprocess.check_output(["node", "-e", script, str(TARGET)], text=True))
        rows = json.loads((ROOT / "database/source-revision-audits/ideal-balanced-coupling-runtime-677.json").read_bytes())["rows"]
        self.assertEqual(actual, [[r["fixed_hypothetical_differential_load_ohm"], r["source_sha256"]] for r in rows])

    def test_bounded_actual_static_runtime(self):
        subprocess.run(["node", "--test", "tests/test_ideal_balanced_coupling_runtime.cjs"],
                       cwd=ROOT, check=True, capture_output=True, timeout=30)

    def test_bounded_csv_adapter(self):
        subprocess.run(["node", "--test", "tests/test_ideal_balanced_coupling_csv.cjs",
                        "tests/test_scoped_signal_csv.cjs", "tests/test_ideal_loaded_blend_csv.cjs"],
                       cwd=ROOT, check=True, capture_output=True, timeout=30)

    def test_local_ui_revision_fence(self):
        subprocess.run(["node", "--test", "tests/test_ideal_balanced_coupling_ui.cjs"],
                       cwd=ROOT, check=True, capture_output=True, timeout=30)

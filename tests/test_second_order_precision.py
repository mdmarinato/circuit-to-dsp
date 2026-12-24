"""Guard native-float biquad stability and make the old false-ready reproducible."""

from fractions import Fraction
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from app import ConverterHandler
from circuit2dsp.converter import analyze_netlist
from circuit2dsp.second_order import SecondOrderPrecisionError, _guard_target_stability, _target_bounds

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "node_modules" / ".bin" / "vultc"
CANARY = b"R1 in a 1\nL1 a out 1\nC1 out 0 1\n"
KICAD_CANARY = b".title KiCad schematic\nR1 /IN int 1\nL1 int /OUT 1\nC1 /OUT GND 1\n.end\n"
DIAGNOSTIC = {"code": "second_order_target_precision", "stage": "export_stability"}

# Exact pre-gate source from a0b2ce0; a regression oracle only.
OLD = """// Series RLC low-pass, bilinear transform at 48000 Hz.
fun filter_sample(x:real, setting:real) : real {
  mem state_1;
  mem state_2;
  val y = (1.0850581416377327e-10) * x + state_1;
  val next_1 = (2.1701162832754653e-10) * x - (-1.9999791664496573e+00) * y + state_2;
  val next_2 = (1.0850581416377327e-10) * x - (9.9997916688368060e-01) * y;
  state_1 = next_1;
  state_2 = next_2;
  return y;
}
fun process(x:real) : real { return filter_sample(x, 1.0); }
fun noteOn(note:int, velocity:int, channel:int) {}
fun noteOff(note:int, channel:int) {}
fun controlChange(control:int, value:int, channel:int) {}
"""

NATIVE_PROBE = r"""
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include "circuit.h"
static uint32_t bits(float f) { uint32_t x; std::memcpy(&x,&f,4); return x; }
int main() {
  const float k1 = FIRST_COEFF;
  const float k2 = SECOND_COEFF;
  std::printf("%08x %08x\n", static_cast<unsigned>(bits(k1)), static_cast<unsigned>(bits(k2)));
  Circuit__ctx_type_0 s{};
  int nonfinite = -1;
  for (int i=0;i<2000000;++i) {
    const float y=Circuit_filter_sample(s,i==0?1.f:0.f,1.f);
    if (!std::isfinite(y) || !std::isfinite(s.state_1) || !std::isfinite(s.state_2)) {
      nonfinite=i;
      break;
    }
  }
  std::printf("%d\n",nonfinite);
  s.state_1 = .25f;
  s.state_2 = k2 * .25f;
  float y = 0;
  for (int i=0;i<2000000;++i) y=Circuit_filter_sample(s,0.f,1.f);
  std::printf("%.17g %.17g %.17g\n", y,s.state_1,s.state_2);
}
"""

JS_PROBE = r"""
const fs=require('node:fs'), vm=require('node:vm');
const code=fs.readFileSync('browser.js','utf8'), box=vm.createContext({});
vm.runInContext(code,box);
const coefficients=Array.from(code.matchAll(/([-+]?[\d.]+(?:e[-+]?\d+)?)\)? \* y/g),p=>Number(p[1]));
const bits=coefficients.map(n=>{const b=Buffer.alloc(8); b.writeDoubleBE(n); return b.toString('hex');});
const s=box.Circuit_filter_sample_init();
s.state_1=.25; s.state_2=.25*coefficients[1];
let last;
for(let i=0;i<2000000;i++)last=box.Circuit_filter_sample(s,0.,1.);
console.log(JSON.stringify({bits,last,states:[s.state_1,s.state_2]}));
"""


def native_trace(folder, mutate=False):
    cpp = folder / "circuit.cpp"
    source = cpp.read_text()
    if mutate:
        assert source.count("-0.999979166884f") == 1
        source = source.replace("-0.999979166884f", "-0.99997907876968384f")
        cpp.write_text(source)
    literals = re.findall(r"([-+]?[\d.]+(?:e[-+]?\d+)?f) \* y", source)
    assert len(literals) == 2
    (folder / "probe.cpp").write_text(
        NATIVE_PROBE.replace("FIRST_COEFF", literals[0]).replace("SECOND_COEFF", literals[1]))
    subprocess.run(["c++", "-std=c++17", "-O2", "-ffp-contract=off", "-I", str(ROOT / "plugins"),
                    "circuit.cpp", "probe.cpp", "-o", "probe"], cwd=folder, check=True, timeout=20)
    hex_line, first_bad, trace = subprocess.check_output(["./probe"], cwd=folder, text=True, timeout=10).splitlines()
    bits = hex_line.split()
    k1, k2 = (Fraction(struct.unpack(">f", bytes.fromhex(b))[0]) for b in bits)
    return bits, (1-k1-k2, 1+k1-k2, 1-abs(k2)), int(first_bad), list(map(float, trace.split()))


class PrecisionHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = HTTPServer(("127.0.0.1", 0), ConverterHandler)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        cls.addr = server.server_address
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(server.shutdown)

    def post(self, mount, route, raw, status, *, accept="application/json"):
        connection = HTTPConnection(*self.addr, timeout=15)
        try:
            connection.request("POST", mount + route, raw, {"Content-Type": "text/plain", "Accept": accept})
            res = connection.getresponse()
            data = res.read()
            self.assertEqual(res.status, status, data)
            return data, res.headers
        finally:
            connection.close()

    def test_canary_cannot_reach_a_biquad_or_passive_fallback(self):
        for mount in ("", "/circuit2vult"):
            for raw in (CANARY, CANARY.replace(b"out 0 1", b"out 0 0.95"),
                        CANARY.replace(b"out 0 1", b"out 0 1.05"), KICAD_CANARY):
                with self.subTest(mount=mount, raw=raw):
                    with self.assertRaises(SecondOrderPrecisionError):
                        analyze_netlist(raw)
                    body, _ = self.post(mount, "/circuit-graph", raw, 200)
                    report = json.loads(body)
                    self.assertEqual(report["diagnostic"], DIAGNOSTIC)
                    self.assertIn("previous circuit remains active", report["message"])
                    self.assertEqual(len(report["graph"]["components"]), 3)
                    self.assertTrue({"netlist", "source", "vult", "kernel"}.isdisjoint(report))
                    for route in ("/convert", "/analyze"):
                        body, _ = self.post(mount, route, raw, 422)
                        report = json.loads(body)
                        self.assertEqual(report["diagnostic"], DIAGNOSTIC)
                        self.assertIn("float32", report["message"])
                        self.assertTrue({"source", "vult", "kernel"}.isdisjoint(report))

    def test_ordinary_profiles_remain_downloadable(self):
        for mount in ("", "/circuit2vult"):
            for raw in (CANARY.replace(b"out 0 1", b"out 0 1m"),
                        (ROOT / "examples" / "series_rlc.cir").read_bytes(),
                        (ROOT / "examples" / "sallen_key.cir").read_bytes()):
                with self.subTest(mount=mount, raw=raw):
                    graph, _ = self.post(mount, "/circuit-graph", raw, 200)
                    self.assertIn("netlist", json.loads(graph))
                    body, headers = self.post(mount, "/convert", raw, 200)
                    self.assertIn("fun filter_sample", body.decode())
                    self.assertIn(".vult", headers["Content-Disposition"])

    def test_same_path_cli_refuses_without_an_artifact(self):
        with TemporaryDirectory() as tmp:
            raw, out = Path(tmp) / "canary.cir", Path(tmp) / "out"
            raw.write_bytes(CANARY)
            result = subprocess.run([sys.executable, str(ROOT / "circuit2vult" / "circuit2vult.py"),
                                     str(raw), "--out", str(out)], capture_output=True, timeout=10)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"float32 coefficient rounding", result.stdout + result.stderr)
            self.assertFalse(any(out.glob("**/*.vult")))


@unittest.skipUnless(COMPILER.is_file() and shutil.which("c++") and shutil.which("node"),
                     "Pinned Vult, Node and a C++ compiler are required")
class CompiledPrecision(unittest.TestCase):
    def setUp(self):
        locked = json.loads((ROOT / "package-lock.json").read_text())["packages"]["node_modules/vult"]
        installed = json.loads((COMPILER.resolve().parent / "package.json").read_text())
        self.assertEqual(locked["version"], "0.4.15", "Requalify coefficient lowering before changing Vult.")
        self.assertEqual(installed["version"], locked["version"])

    def test_actual_browser_and_float_kernel_reproduce_old_failure_and_ulp_mutation(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "Circuit.vult").write_text(OLD)
            base = [str(COMPILER), "-samplerate", "48000"]
            command = base + ["-ccode", "-o", "circuit", "Circuit.vult"]
            subprocess.run(command, cwd=folder, check=True, timeout=15)
            code = subprocess.check_output(base + ["-jscode", "Circuit.vult"], cwd=folder, timeout=15)
            (folder / "browser.js").write_bytes(code)
            browser = json.loads(subprocess.check_output(["node", "-e", JS_PROBE], cwd=folder, timeout=10))
            self.assertEqual(browser["bits"], ["3fffffea2789586f", "bfefffd44f4e56e3"])
            k1, k2 = (Fraction(struct.unpack(">d", bytes.fromhex(b))[0]) for b in browser["bits"])
            self.assertGreater(1-k1-k2, 0)
            self.assertLess(max(abs(v) for v in [browser["last"], *browser["states"]]), 1e-9)
            bits, margins, nonfinite, trace = native_trace(folder)
            self.assertEqual(bits, ["3fffff51", "bf7ffea2"])
            self.assertEqual(margins[0], 0)
            self.assertEqual(nonfinite, -1)
            self.assertEqual(trace[0], .25)
            with self.assertRaises(SecondOrderPrecisionError):
                _guard_target_stability(-1.9999791664496573, .9999791668836806)
            self.assertLessEqual(_target_bounds(-1.9999791664496573)[0],
                                 -Fraction(struct.unpack(">f", bytes.fromhex(bits[0]))[0]))
            bits, margins, nonfinite, _ = native_trace(folder, mutate=True)
            self.assertEqual(bits, ["3fffff51", "bf7ffea1"])
            self.assertEqual(margins[0], -Fraction(1, 2**24))
            self.assertGreater(nonfinite, 48000)
            self.assertLess(nonfinite, 700000)

    def test_verified_ordinary_profiles_compile_and_finite_raw_states_decay(self):
        for name in ("series_rlc.cir", "sallen_key.cir"):
            with TemporaryDirectory() as tmp, self.subTest(profile=name):
                folder = Path(tmp)
                model = analyze_netlist((ROOT / "examples" / name).read_bytes())
                (folder / "Circuit.vult").write_text(model["source"])
                base = [str(COMPILER), "-samplerate", "48000"]
                subprocess.run(base + ["-ccode", "-o", "circuit", "Circuit.vult"],
                               cwd=folder, check=True, timeout=15)
                code = subprocess.check_output(base + ["-jscode", "Circuit.vult"], cwd=folder, timeout=15)
                (folder / "browser.js").write_bytes(code)
                browser = json.loads(subprocess.check_output(["node", "-e", JS_PROBE],
                                                             cwd=folder, timeout=10))
                _, margins, nonfinite, trace = native_trace(folder)
                self.assertTrue(all(m > 0 for m in margins))
                self.assertEqual(nonfinite, -1)
                self.assertTrue(all(math.isfinite(x) and abs(x) < 1e-8
                                    for x in [*trace, browser["last"], *browser["states"]]))

"""Long numeric raw-state checks around independent sub-nanosecond group brackets."""

from decimal import Decimal, localcontext
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from circuit2vult.native_self_sensing_sw_c99 import emit_c

RATE = 96000
# Authored engineering fixture. Only the capacitance changes to straddle edges.
DECK = """Authored long group edge
Vsrc supply 0 10
Rcharge supply ramp 10k
Cstore ramp 0 {cap} IC=0
Switch ramp 0 ramp 0 ideal OFF
.model ideal SW(RON=100 ROFF=1g VT=5 VH=2)
.tran 1m 135 UIC
.end"""

HARNESS = r"""
#include <stdio.h>
#include <string.h>

int main(void) {
    enum { group = 64 };
    c2d_sw_state full, split;
    double voltage[group], sliced_voltage[group];
    unsigned char state[group], sliced_state[group];
    unsigned previous = 0;
    c2d_sw_reset(&full);
    c2d_sw_reset(&split);
    for (unsigned start = 0; start <= TARGET; start += group) {
        c2d_sw_process(&full, voltage, state, group);
        c2d_sw_process(&split, sliced_voltage, sliced_state, 17);
        c2d_sw_process(&split, sliced_voltage + 17, sliced_state + 17, 0);
        c2d_sw_process(&split, sliced_voltage + 17, sliced_state + 17, 47);
        if (memcmp(voltage, sliced_voltage, sizeof(voltage)) ||
            memcmp(state, sliced_state, sizeof(state)) ||
            full.time != split.time || full.correction != split.correction || full.steady != split.steady)
            return 5;
        if (start == TARGET) {
            printf("%u %u %u %.17g\n", previous, (unsigned)state[0], (unsigned)state[1],
                   full.time - full.correction);
            return 0;
        }
        previous = state[group - 1];
    }
    return 6;
}
"""


def fixture(target, reopen, offset_ns):
    """Construct an independent exact-C decimal bracket around a group edge."""
    with localcontext() as ctx:
        ctx.prec = 50
        v, r, ron, roff, lo, hi = map(Decimal, ("10", "10000", "100", "1e9", "3", "7"))
        gon, goff = 1 / r + 1 / ron, 1 / r + 1 / roff
        on, off = (v / r / g for g in (gon, goff))
        # Factors convert capacitance to elapsed seconds for each segment.
        first_factor = (off / (off - hi)).ln() / goff
        close_factor = ((off - lo) / (off - hi)).ln() / goff
        open_factor = ((hi - on) / (lo - on)).ln() / gon
        cycle_factor = open_factor + close_factor
        factor = first_factor + (2 * cycle_factor + open_factor if reopen else 0)
        boundary = Decimal(target) / RATE
        units = ((boundary + Decimal(offset_ns) * Decimal("1e-9")) / factor
                 * Decimal("1e14")).to_integral_value()
        cap = units * Decimal("1e-14")
        event = cap * factor
        phase_at_group_end = Decimal(target + 64) / RATE - cap * (
            first_factor + (2 * cycle_factor if reopen else 0))
        return (DECK.format(cap=f"{units:.0f}e-14").encode(),
                float((event - boundary) * Decimal("1e9")), float(phase_at_group_end))


@unittest.skipUnless(shutil.which("cc"), "C99 compiler unavailable")
class LongRunStateTest(unittest.TestCase):
    def test_closed_state_and_phase_on_both_sides_of_long_group_edges(self):
        with TemporaryDirectory() as tmp:
            src, exe = Path(tmp) / "kernel.c", Path(tmp) / "run"
            for target, reopen in ((5759936, False), (11519936, True)):
                self.assertEqual(target % 64, 0)
                for sign in (-1, 1):
                    with self.subTest(target=target, reopen=reopen, sign=sign):
                        raw, edge_ns, phase = fixture(target, reopen, ".25" if sign > 0 else "-.25")
                        self.assertGreater(edge_ns * sign, .1)
                        self.assertLess(abs(edge_ns), .5)
                        src.write_text(emit_c(raw, RATE) + f"\n#define TARGET {target}u\n" + HARNESS)
                        subprocess.run(["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror",
                                        "-pedantic", str(src), "-lm", "-o", str(exe)], check=True, timeout=10)
                        prev, now, after, measured_phase = subprocess.check_output(
                            [str(exe)], text=True, timeout=10).split()
                        before_state, after_state = (1, 0) if reopen else (0, 1)
                        self.assertEqual(tuple(map(int, (prev, now, after))),
                                         (before_state, after_state if sign < 0 else before_state, after_state))
                        self.assertAlmostEqual(float(measured_phase), phase, delta=2e-11)


# The long FIR test uses its own high-precision voltage integral near first
# close: subtracting long absolute binary64 areas can hide a timing error.
def independent_long_window(raw, target, count):
    import numpy as np
    from circuit2vult.native_self_sensing_sw_band import fir

    with localcontext() as ctx:
        ctx.prec = 50
        cap = Decimal(raw.splitlines()[3].split()[3].decode())
        v, r, ron, roff, threshold = map(Decimal, ("10", "10000", "100", "1e9", "7"))
        g_off, g_on = 1/r + 1/roff, 1/r + 1/ron
        off, on = v/r/g_off, v/r/g_on
        tau_0, tau_1 = cap/g_off, cap/g_on
        first_close = tau_0 * (off/(off-threshold)).ln()

        def area(t, start, goal, tau):
            return goal*t + (start-goal)*tau*(1-(-t/tau).exp())

        before = area(first_close, 0, off, tau_0)

        def primitive(t):
            if t <= first_close:
                return area(t, 0, off, tau_0)
            return before + area(t-first_close, threshold, on, tau_1)

        h = 1/Decimal(8 * RATE)
        half = Decimal(".5")
        means = np.array([float((primitive((Decimal(k)+half)*h) - primitive((Decimal(k)-half)*h))/h)
                          for k in range(target*8-512, (target+count-1)*8+1)])
        filtered = np.convolve(means, fir(), mode="valid")[::8]
        return filtered, float((Decimal(target+count-1)+Decimal(1)/16)/RATE - first_close)


@unittest.skipUnless(shutil.which("cc"), "C99 compiler unavailable")
class LongRunStreamTest(unittest.TestCase):
    def test_both_causal_stream_modes_match_long_decimal_voltage_and_phase(self):
        import numpy as np
        from circuit2vult.native_self_sensing_sw_stream import emit_stream_c, emit_stream_recurrence_c

        target, count = 5759936, 192
        raw, _, _ = fixture(target, False, ".25")
        expected, expected_phase = independent_long_window(raw, target, count)
        with TemporaryDirectory() as tmp:
            src, exe = Path(tmp) / "stream.c", Path(tmp) / "run"
            for emit in (emit_stream_c, emit_stream_recurrence_c):
                with self.subTest(emit=emit.__name__):
                    src.write_text(emit(raw, RATE) + f"""
#include <stdio.h>
int main(void) {{
    c2d_sw_stream_state s;
    double y[64];
    c2d_sw_stream_reset(&s);
    for (unsigned group=0; group < {target+count}u; group+=64) {{
        c2d_sw_stream_process(&s, y, 64);
        if (group >= {target}u)
            for (unsigned i=0; i<64; ++i) printf("%.17g\\n", y[i]);
    }}
    if (s.phase != 1) return 3;
    printf("%.17g\\n", s.elapsed - s.correction);
    return 0;
}}
""")
                    subprocess.run(["cc", "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic",
                                    str(src), "-lm", "-o", str(exe)], check=True, timeout=10)
                    measured = np.fromstring(subprocess.check_output([str(exe)], text=True, timeout=15),
                                             sep=" ")
                    self.assertEqual(len(measured), count+1)
                    self.assertLess(float(np.max(np.abs(measured[:-1] - expected))), 2e-8)
                    self.assertAlmostEqual(measured[-1], expected_phase, delta=2e-11)

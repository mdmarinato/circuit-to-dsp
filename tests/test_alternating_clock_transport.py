"""Authored alternating-clock transport lab, never a product/hardware BBD model."""
from fractions import Fraction as F
import unittest

# Units are host frames, and rate is transfers (half-clock cycles) per frame.
CLOCK = ((0, 8, F(1, 2)), (8, 13, F(2, 3)), (13, 23, F(0)), (23, 65, F(4, 3)))


def transport(stages, block_ends, *, flush_on_restart=False):
    cells = [None] * stages
    phase = F(0)
    cursor = F(0)
    ordinal = 0
    out, strobes = [], []
    loaded = 0
    for end in block_ends:
        for start, stop, rate in CLOCK:
            if not start <= cursor < stop or cursor >= end:
                continue
            limit = min(end, stop)
            if rate == 0:
                cursor = F(limit)
                continue
            while cursor < limit:
                distance = (1 - phase) / rate
                if cursor + distance > limit:
                    phase += (limit - cursor) * rate
                    cursor = F(limit)
                    break
                cursor += distance
                phase = F(0)
                strobes.append(cursor)
                if flush_on_restart and ordinal == 7:
                    cells = [None] * stages
                # Move old tokens along alternating disjoint pairs. The
                # oldest terminal is drained before replacing it.
                for target in range(stages - 1, 0, -1):
                    if target % 2 == ordinal % 2:
                        if target == stages - 1 and cells[target - 1] is not None:
                            out.append((cursor, cells[target - 1]))
                            cells[target - 1] = None
                        else:
                            cells[target], cells[target - 1] = cells[target - 1], None
                if ordinal % 2 == 0:
                    cells[0] = ordinal
                    loaded += 1
                ordinal += 1
    return strobes, out, loaded, sum(token is not None for token in cells)


def oracle(stages):
    # Invert global integral explicitly, not the cursor/remainder algorithm.
    def time(edge):
        if edge <= 4:
            return F(edge * 2)
        if edge <= 7:
            return F(8) + F(edge - 4) * F(3, 2)
        return F(23) + (F(edge) - F(22, 3)) * F(3, 4)

    events = [time(edge) for edge in range(1, 64)]
    emitted = [(events[token + stages - 1], token)
               for token in range(0, 64 - stages, 2)]
    return events, emitted


class AlternatingClockTransportTests(unittest.TestCase):
    def test_exact_ordinal_transport_and_conservation_across_splits(self):
        for stages in (8, 16, 32):
            events, expected = oracle(stages)
            for cuts in ([65], [8, 10, 13, 17, 23, 24, 40, 65], list(range(1, 66))):
                with self.subTest(stages=stages, chunks=len(cuts)):
                    strobes, actual, loaded, resident = transport(stages, cuts)
                    self.assertEqual(events, strobes)
                    self.assertEqual(expected, actual)
                    self.assertEqual(0, sum(13 < edge <= 23 for edge in strobes))
                    self.assertEqual(1, strobes.count(F(8)))
                    self.assertEqual(F(47, 2), strobes[7])
                    self.assertEqual(len(strobes), len(set(strobes)))
                    self.assertEqual(32, loaded)
                    self.assertEqual(loaded, len(actual) + resident)

    def test_flush_on_restart_and_current_period_shortcut_are_falsified(self):
        events, expected = oracle(8)
        _, actual, loaded, resident = transport(8, [8, 13, 23, 65], flush_on_restart=True)
        self.assertGreater(loaded, len(actual) + resident)
        self.assertNotEqual(expected, actual)
        # First token spans jump and halt; replacing its time by a delay
        # computed using only the active period at release must be wrong.
        release_time, seed = expected[0]
        self.assertEqual(0, seed)
        self.assertNotEqual(release_time, events[seed] + 7 * F(3, 4))

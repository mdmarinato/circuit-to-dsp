from unittest import TestCase
from scripts.check_bmc077_transition import measure, orders


class Transition(TestCase):
    def test_carry_orders(self):
        rows = measure()
        self.assertEqual(len(rows), 126)
        for r in rows:
            seen = set()
            for trace in orders(r["start"], r["stop"]):
                self.assertEqual(trace[-1], r["stop"])
                seen.update(trace)
            self.assertEqual(sorted(seen), r["possibilities"])
        for row in rows[62:64]:
            self.assertEqual(row["possibilities"], list(range(64)))
            self.assertEqual(row["orders"], 720)

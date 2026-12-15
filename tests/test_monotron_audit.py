from unittest import TestCase
from unittest.mock import patch

from circuit2dsp.monotron_audit import audit_monotron, touches, wire_segments


class MonotronAuditTests(TestCase):
    def statuses(self, audit):
        return {(pin["component"], pin["side"]): pin["status"] for pin in audit["terminals"]}

    def test_intact_branch_matches_all_six_terminals(self):
        audit = audit_monotron()
        self.assertEqual(set(self.statuses(audit).values()), {"verified"})
        self.assertEqual(
            audit["netlist"].splitlines()[1:-1],
            ["R71 in series 4.7k", "C21 series out 3300p", "R73 in out 5.6k", "RLOAD out 0 10k"],
        )

    def test_open_wire_splits_only_the_series_connection(self):
        audit = audit_monotron(open_wire=True)
        statuses = self.statuses(audit)
        self.assertEqual({pin for pin, state in statuses.items() if state == "open"},
                         {("R71", "right"), ("C21", "left")})
        self.assertEqual(list(statuses.values()).count("verified"), 4)
        self.assertIsNone(audit["netlist"])

    def test_missing_terminal_is_pending(self):
        def without_lead(page, bounds):
            return (wire for wire in wire_segments(page, bounds) if not touches((630.75, 188.82), wire))

        with patch("circuit2dsp.monotron_audit.wire_segments", without_lead):
            audit = audit_monotron()
        self.assertEqual(self.statuses(audit)["R71", "left"], "pending")
        self.assertIsNone(audit["netlist"])

    def test_unintended_join_is_a_mismatch(self):
        def joined(page, bounds):
            yield from wire_segments(page, bounds)
            yield (630.75, 188.82), (640.14, 188.82)

        with patch("circuit2dsp.monotron_audit.wire_segments", joined):
            audit = audit_monotron()
        self.assertEqual(self.statuses(audit)["R71", "left"], "mismatch")
        self.assertEqual(self.statuses(audit)["R71", "right"], "mismatch")
        self.assertIsNone(audit["netlist"])

"""Keep near-zero startup distinct from real switching in the engine trace."""
import unittest

from scripts.check_circuitjs_relaxation_engine import parse_trace, summary, unique_edit


def mock_trace(output):
    return "\n".join(
        f"{i + 1} 0 0 {v/2} {v} | " + "0 " * 12 for i, v in enumerate(output)
    )


class CircuitJSRelaxationEngineTest(unittest.TestCase):
    def test_near_zero_drift_does_not_count_as_a_rail_edge(self):
        choices = [-.1, .1, 11, -11, 11, -11, 11, -11, 11]
        values = summary(parse_trace(mock_trace(choices), len(choices)))
        self.assertEqual(values["first_positive_rail_sample_s"], 3)
        self.assertEqual(values["first_full_rising_bracket_s"], [4, 5])
        self.assertEqual(values["full_rising_edges"], 3)

    def test_partial_and_wrong_node_traces_fail(self):
        good = mock_trace([-15, 15])
        for bad in (good.replace("15.0 ", "nan ", 1).replace(" 15 |", " nan |"),
                    good.replace("2 0 0 7.5", "2 0 0 3"),
                    good.replace("2 0 0", "1 0 0"), good + "\nstop convergence"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_trace(bad, 2)

    def test_ambiguously_changed_controls_are_rejected(self):
        with self.assertRaises(ValueError):
            unique_edit(b"y y", b"y", b"z")
        with self.assertRaises(ValueError):
            unique_edit(b"z", b"y", b"z")
        self.assertEqual(unique_edit(b"x y", b"y", b"z"), b"x z")

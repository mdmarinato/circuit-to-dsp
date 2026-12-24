"""Parser negatives for the opt-in Ardour smoke; these do not launch a DAW."""
import unittest

from scripts.check_ardour_leveler_session import UID, envelope_trace


def trace(mode, values):
    return "\n".join([
        *(f"WET_TRACE {frame} {value} {value}" for frame, value in
          zip((1024, 2048, 3072), values)),
        f"WET_ENVELOPE {mode} {UID} 48000",
    ])


PLAY = trace("Play", ("0.520833313", "0.734375000", "0.750000000"))
OFF = trace("Off", ("1.000000000",) * 3)


class ArdourTraceTests(unittest.TestCase):
    def test_positive_modes(self):
        self.assertEqual(envelope_trace(PLAY, "Play")[3072], 0.75)
        self.assertEqual(envelope_trace(OFF, "Off")[3072], 1.0)

    def test_wrong_mode_or_substituted_trace(self):
        for log in (PLAY, PLAY.replace("ENVELOPE Play", "ENVELOPE Off")):
            with self.subTest(log=log), self.assertRaises(ValueError):
                envelope_trace(log, "Off")
        with self.assertRaises(ValueError):
            envelope_trace(OFF.replace("ENVELOPE Off", "ENVELOPE Play"), "Play")

    def test_missing_duplicate_and_wrong_frames(self):
        lines = PLAY.splitlines()
        for log in ("\n".join(lines[1:]), PLAY + "\n" + lines[0],
                    PLAY.replace(" 1024 ", " 1025 "), PLAY + "\n" + lines[-1]):
            with self.subTest(log=log), self.assertRaises(ValueError):
                envelope_trace(log, "Play")

    def test_marker_order_and_extra_identity(self):
        first, second, third, identity = PLAY.splitlines()
        for lines in ((second, first, third, identity), (identity, first, second, third),
                      (first, second, third, identity, identity.replace("Play", "Off"))):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                envelope_trace("\n".join(lines), "Play")

    def test_bad_numeric_tokens_and_disagreement(self):
        for value in ("nan", "inf", "0.520000000", "0.520833313 extra"):
            log = PLAY.replace("0.520833313", value, 1)
            with self.subTest(log=log), self.assertRaises(ValueError):
                envelope_trace(log, "Play")

    def test_bounds_progress_and_settle(self):
        for values in (("0.300000000", "0.734375000", "0.750000000"),
                       ("0.680000000", "0.680000000", "0.750000000"),
                       ("0.520833313", "0.734375000", "0.740000000")):
            with self.subTest(values=values), self.assertRaises(ValueError):
                envelope_trace(trace("Play", values), "Play")

    def test_identity_and_rate(self):
        for log in (PLAY.replace(UID, "0" * 32), PLAY.replace("48000", "44100")):
            with self.subTest(log=log), self.assertRaises(ValueError):
                envelope_trace(log, "Play")

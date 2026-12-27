"""Use the text compressor parser and HTTP dispatch without generating media."""
from hashlib import sha256
from http.client import HTTPConnection
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
import unittest
from unittest.mock import patch

from app import ConverterHandler
from circuit2vult.compressor_factory import compile_compressor, emit_compressor_c
from circuit2vult.compressor_upload import is_compressor_candidate


ORIGINAL = (Path(__file__).resolve().parents[1] / "fixtures/factory/feedforward-compressor.cir").read_bytes()
SPACED = b"""Whitespace-only behavioral syntax control
Brect rect 0 V = ABS( V( in ) )
Bcharge 0 env I = MAX( V( rect ) - V( env ) , 0 ) / 10000
Bdischarge env 0 I\t=\tmax(v(env) - v(rect), 0) / 80000
Cdet env 0 1u
Bgain gain 0 V = exp( - 0.75 * ln( max( 1 , v( env ) / 0.25 ) ) )
Bout out 0 V = V( in ) * V( gain )
.end
"""


class CompressorSpacing(unittest.TestCase):
    def test_equivalent_whitespace_preserves_compiled_c99(self):
        self.assertTrue(is_compressor_candidate(SPACED))
        expected = compile_compressor(ORIGINAL)
        actual = compile_compressor(SPACED)
        self.assertEqual(expected, actual)
        self.assertEqual(emit_compressor_c(expected), emit_compressor_c(actual))
        self.assertEqual(expected, compile_compressor(SPACED.replace(b"\n", b"\r\n")))

    def test_whitespace_does_not_merge_identifiers_numbers_or_directives(self):
        for before, after in (
            (b"ABS", b"AB S"),
            (b"ABS(", b"ABS ("),
            (b"V( in )", b"V ( in )"),
            (b"10000", b"10 000"),
            (b"0.25", b"0. 25"),
            (b"in )", b"i n )"),
            (b"0.75", b"7.5e -1"),
            (b"* ln", b"** ln"),
            (b"0.25", b"0.25 ; injected"),
            (b"0.25", b"0.25\x0b"),
            (b"0.25", b"0.25\n.include other.cir"),
        ):
            with self.subTest(after=after), self.assertRaises(ValueError):
                compile_compressor(SPACED.replace(before, after, 1))

    def test_both_studio_mounts_use_the_same_compiler_with_original_bytes(self):
        def code_only(raw):
            self.assertEqual(raw, SPACED)
            return {
                "source_sha256": sha256(raw).hexdigest(),
                "c_source": emit_compressor_c(compile_compressor(raw)),
            }

        with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                # Intercept before previews: this validates dispatch and compilation, not WAV playback.
                with patch("app.compressor_artifacts", side_effect=code_only) as branch:
                    for mount in ("", "/circuit2vult"):
                        link = HTTPConnection(*server.server_address, timeout=5)
                        try:
                            link.request("POST", mount + "/circuit-graph", SPACED, {"Content-Type": "text/plain"})
                            response = link.getresponse()
                            raw = response.read()
                            self.assertEqual(response.status, 200, raw)
                            report = json.loads(raw)
                            self.assertEqual(report["source_sha256"], sha256(SPACED).hexdigest())
                            self.assertEqual(report["c_source"], emit_compressor_c(compile_compressor(ORIGINAL)))
                        finally:
                            link.close()
                    self.assertEqual(branch.call_count, 2)
            finally:
                server.shutdown()
                thread.join()

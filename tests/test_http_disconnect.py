"""Browser cancellation is not an unexpected server write failure."""

import unittest
from unittest.mock import Mock

from app import ConverterHandler


class HttpDisconnectTests(unittest.TestCase):
    def handler(self):
        handler = ConverterHandler.__new__(ConverterHandler)
        handler.close_connection = False
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()
        handler.wfile = Mock()
        return handler

    def test_client_disconnect_closes_the_response(self):
        for failing_step, error in (("end_headers", ConnectionResetError),
                                    ("wfile.write", BrokenPipeError)):
            with self.subTest(step=failing_step):
                handler = self.handler()
                writer = handler.end_headers if failing_step == "end_headers" else handler.wfile.write
                writer.side_effect = error
                handler.reply(200, "text/plain", b"report")
                self.assertTrue(handler.close_connection)

    def test_other_write_failures_are_not_hidden(self):
        handler = self.handler()
        handler.wfile.write.side_effect = OSError("unexpected write error")
        with self.assertRaisesRegex(OSError, "unexpected write error"):
            handler.reply(200, "text/plain", b"report")

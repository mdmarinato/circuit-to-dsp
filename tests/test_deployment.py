"""Check deployment requests without contacting the public service."""

from io import BytesIO
from unittest import TestCase
from unittest.mock import call, patch
from urllib.error import HTTPError

from scripts import check_deployment as deployment


class DeploymentTests(TestCase):
    def test_get_and_ac_upload_identify_the_checker(self):
        host = deployment.HOSTS[0]
        mime = "application/octet-stream; review-bytes=2"
        with patch.object(
            deployment, "urlopen", side_effect=[BytesIO(b"page"), BytesIO(b"export")]
        ) as send:
            self.assertEqual(deployment.fetch(host + "/"), b"page")
            self.assertEqual(deployment.fetch(host + "/schematic-ac", b"{}image", mime), b"export")
        page, upload = [c.args[0] for c in send.call_args_list]
        for request in (page, upload):
            self.assertTrue(
                request.get_header("User-agent").startswith("Circuit2DSP-Deployment-Check/")
            )
            self.assertEqual(request.get_header("Cache-control"), "no-cache")
        self.assertEqual(page.get_method(), "GET")
        self.assertEqual(upload.get_method(), "POST")
        self.assertEqual(upload.get_header("Content-type"), mime)
        self.assertEqual(upload.data, b"{}image")

    def test_denied_page_names_the_endpoint_and_still_checks_the_other_host(self):
        url = deployment.HOSTS[0] + "/"
        denied = HTTPError(url, 403, "Forbidden", {}, BytesIO(b"error code: 1010"))
        with patch.object(deployment, "urlopen", side_effect=denied):
            with self.assertRaises(ValueError) as failure:
                deployment.fetch(url)
        self.assertIn(f"GET {url} returned HTTP 403", str(failure.exception))
        with patch.object(deployment, "check", side_effect=[failure.exception, None]) as check:
            with self.assertRaises(SystemExit) as status:
                deployment.main(["--public"])
            self.assertIn("HTTP 403", str(status.exception))
            self.assertEqual(check.call_args_list, [call(host) for host in deployment.HOSTS])

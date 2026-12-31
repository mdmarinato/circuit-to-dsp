from http.server import HTTPServer
from threading import Thread
from unittest import TestCase
from unittest.mock import patch
from app import ConverterHandler
from scripts.check_deployment import check_source_catalog
class SourceCatalogDeploymentTests(TestCase):
    @classmethod
    def setUpClass(cls):
        s=HTTPServer(("127.0.0.1",0),ConverterHandler)
        cls.origin=f"http://127.0.0.1:{s.server_port}"
        t=Thread(target=s.serve_forever,daemon=True);t.start()
        cls.addClassCleanup(s.server_close);cls.addClassCleanup(t.join);cls.addClassCleanup(s.shutdown)
    def test_both_actual_local_mounts(self):
        for p in ("","/circuit2vult"):check_source_catalog(self.origin+p)
    def test_missing_link_and_stale_asset_refused(self):
        from scripts.check_deployment import fetch
        for control in ("link","asset"):
            def changed(url,*args,**kwargs):
                data=fetch(url,*args,**kwargs)
                if control=="link" and url.endswith("/"):return data.replace(b'href="source-catalog.html"',b'href="old.html"')
                if control=="asset" and url.endswith("/source-catalog-filter.js"):return b"stale"
                return data
            with patch("scripts.check_deployment.fetch",side_effect=changed),self.assertRaises(ValueError):
                check_source_catalog(self.origin)

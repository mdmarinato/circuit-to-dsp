"""Validate compact evidence together with its exact bounded full-row archive."""
import gzip
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from scripts.check_schematic_test_cases import ROOT, LEGACY_PACKED, validate_packed_evidence


class CatalogPackedEvidenceTest(TestCase):
    def test_actual_receipt_and_legacy_pins(self):
        refs=["database/source-revision-audits/bmc094-tl084-boundary-713.json",
              "database/source-revision-audits/bmc094-tl084-boundary-713.json.gz"]
        validate_packed_evidence(refs,ROOT,"actual")
        validate_packed_evidence(LEGACY_PACKED,ROOT,"legacy")
        for ref in refs:
            with self.assertRaises(ValueError):
                validate_packed_evidence([ref],ROOT,"missing pair")

    def test_mutations(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            summary="receipt.json";archive=summary+".gz"
            full={"scope":"conditional","rows":[{"pass":True},{"pass":False}]}
            raw=json.dumps(full,sort_keys=True).encode()
            packed=gzip.compress(raw,mtime=0)
            meta={"scope":"conditional","row_count":2,"full_receipt_path":archive,
                  "full_receipt_gzip_sha256":sha256(packed).hexdigest(),
                  "full_receipt_uncompressed_sha256":sha256(raw).hexdigest()}
            z=root/archive;p=root/summary
            z.write_bytes(packed);p.write_text(json.dumps(meta))
            refs=[summary,archive]
            validate_packed_evidence(refs,root,"fixture")
            for key,value in (("row_count",1),("scope","promoted"),("full_receipt_path","wrong"),
                              ("full_receipt_uncompressed_sha256","0"*64)):
                p.write_text(json.dumps({**meta,key:value}))
                with self.assertRaises(ValueError):validate_packed_evidence(refs,root,"mutation")
            p.write_text(json.dumps(meta))
            z.write_bytes(packed+b"changed")
            with self.assertRaises(ValueError):validate_packed_evidence(refs,root,"changed archive")
            z.write_bytes(packed)
            with patch("scripts.check_schematic_test_cases.PACKED_RAW_LIMIT",1):
                with self.assertRaises(ValueError):validate_packed_evidence(refs,root,"raw bound")
            with patch("scripts.check_schematic_test_cases.PACKED_ARCHIVE_LIMIT",1):
                with self.assertRaises(ValueError):validate_packed_evidence(refs,root,"zip bound")
            z.unlink()
            with self.assertRaises(ValueError):validate_packed_evidence([summary],root,"missing archive")
            z.write_bytes(packed);p.unlink()
            with self.assertRaises(ValueError):validate_packed_evidence([archive],root,"missing summary")

"""Validator audit must keep real refusals distinct from optional skips."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from scripts import check_clap_validator_protocol as study


class ClapValidatorProtocolTests(unittest.TestCase):
    def test_normalized_scan_timing_only_not_other_details(self):
        p=Path("/tmp/owned.clap")
        def row(name,status,details):
            return {"test":{"plugin-library":{"test":name,"path":str(p)}},"status":{"code":status,"details":details},"duration":{"secs":0,"nanos":42}}
        first={"results":[row("scan-time","success","The plugin can be scanned in 3 milliseconds."),
                          row("param-conversions","crashed","attempt to divide by zero. This is a bug in the validator")]}
        second={"results":[row("scan-time","success","The plugin can be scanned in 0 milliseconds."),first["results"][1]]}
        self.assertEqual(study.normalize(json.dumps(first),{"owned":p}),study.normalize(json.dumps(second),{"owned":p}))
        self.assertEqual(study.normalize(json.dumps(first),{"owned":p})[0]["status"],"crashed")
        second["results"][1]=row("param-conversions","failed","unexpected error")
        self.assertNotEqual(study.normalize(json.dumps(first),{"owned":p}),study.normalize(json.dumps(second),{"owned":p}))

    def test_unknown_path_or_duplicate_refuses(self):
        p=Path("/tmp/owned.clap")
        row={"test":{"plugin-library":{"test":"scan-time","path":str(p)}},"status":{"code":"success","details":None}}
        with self.assertRaisesRegex(ValueError,"Unowned"):
            study.normalize(json.dumps({"results":[row]}),{"other":Path("/tmp/other.clap")})
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            study.normalize(json.dumps({"results":[row,row]}),{"owned":p})

    def test_wrong_validator_rejected_before_execution(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"wrong";p.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError,"pinned official"):
                study.checked(p,Path(t),{},Path(t)/"out",False)

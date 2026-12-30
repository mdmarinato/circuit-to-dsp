"""The isolated runner preserves verification targets and original exit codes."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.run_isolated_checks import isolated_environment,run,XDG_DIRS,ROOT


class IsolatedCheckTests(unittest.TestCase):
    def test_private_writable_environment_and_cleanup(self):
        original={"HOME":"/unchanged","XDG_CACHE_HOME":"/personal/cache","OTHER":"keep"}
        with isolated_environment(original) as env:
            self.assertEqual(env["HOME"],original["HOME"])
            self.assertEqual(env["OTHER"],"keep")
            roots=[Path(env[key]) for key in XDG_DIRS]
            self.assertEqual(len(set(roots)),4)
            for path in roots:
                self.assertTrue(path.is_dir())
                (path/"test").write_text("ok")
            self.assertEqual(original["XDG_CACHE_HOME"],"/personal/cache")
        self.assertTrue(all(not p.exists() for p in roots))

    def test_exact_make_target_and_result(self):
        seen=[]
        def fake(args,**kwargs):
            seen.append((args,kwargs))
            self.assertTrue(all(Path(kwargs["env"][key]).is_dir() for key in XDG_DIRS))
            return subprocess.CompletedProcess(args,7)
        with patch("scripts.run_isolated_checks.subprocess.run",side_effect=fake):
            self.assertEqual(run("unit-tests",python="/fake/python path"),7)
        args,kwargs=seen[0]
        self.assertEqual(args,["make","PYTHON='/fake/python path'","unit-tests"])
        self.assertEqual(kwargs["cwd"],ROOT)
        self.assertTrue(all(not Path(kwargs["env"][key]).exists() for key in XDG_DIRS))
        with self.assertRaises(ValueError):
            run("unexpected")

    @unittest.skipUnless(shutil.which("kicad-cli"),"KiCad 10 required")
    def test_real_self_contained_spice_export_in_isolated_config(self):
        fixture=ROOT/"fixtures/kicad/two_reservoir_leveler.kicad_sch"
        with isolated_environment() as env, tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/"input.kicad_sch").write_bytes(fixture.read_bytes())
            subprocess.run(["kicad-cli","sch","export","netlist","--format","spice","-o","output.cir","input.kicad_sch"],
                           cwd=folder,env=env,check=True,capture_output=True,timeout=30)
            self.assertCountEqual((folder/"output.cir").read_bytes().splitlines(),
                                  (ROOT/"fixtures/kicad/two_reservoir_leveler-export.cir").read_bytes().splitlines())

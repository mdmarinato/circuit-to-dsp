"""Run the three-user-journey trial; preserve exact, scoped Linux evidence."""
import argparse
from hashlib import sha256
from http.server import HTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Thread
import wave

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import ConverterHandler
import numpy as np


def run(args, **kwargs):
    return subprocess.run(args,cwd=ROOT,check=True,timeout=480,**kwargs)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def compressor_trial(out, dpf, require_plugin):
    out.mkdir()
    fixture=[]
    if require_plugin:
        export=out/"compressor-input.xml"
        run(["kicad-cli","sch","export","netlist","--format","kicadxml","-o",export,
             ROOT/"fixtures/kicad/feedforward_compressor.kicad_sch"])
        fixture=[export]
    with HTTPServer(("127.0.0.1",0),ConverterHandler) as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            run(["node","scripts/check_factory_trial.cjs",f"http://127.0.0.1:{server.server_port}/",out,
                 "required" if require_plugin else "optional",*fixture])
        finally:
            server.shutdown()
    harness=out/"check.c"
    harness.write_text("""#include <stdio.h>
#include "compressor.c"
int main(void) {
  CompressorState s;
  if (!compressor_init(&s,48000)) return 1;
  int lo,hi;
  while ((lo=getchar())!=EOF && (hi=getchar())!=EOF) {
    int u=lo+(hi<<8), x=u>=32768?u-65536:u;
    unsigned q=(unsigned)(int)floor(32768*compressor_next(&s,x/32768.0)+0.5);
    if (putchar(q&255)==EOF || putchar((q>>8)&255)==EOF) return 2;
  }
  return 0;
}
""",encoding="ascii")
    exe=out/"oracle"
    run([os.environ.get("CC","cc"),"-std=c99","-Wall","-Wextra","-Werror",harness,"-lm","-o",exe])
    def pcm(name):
        with wave.open(str(out/name),"rb") as source:
            assert (source.getnchannels(),source.getsampwidth(),source.getframerate(),source.getnframes())==(1,2,48000,96000)
            return source.readframes(source.getnframes())
    actual=np.frombuffer(pcm("processed.wav"),dtype="<i2").astype(np.int32)
    expected=np.frombuffer(run([exe],input=pcm("dry.wav"),capture_output=True).stdout,dtype="<i2").astype(np.int32)
    assert actual.shape==expected.shape
    error=int(np.max(np.abs(actual-expected)))
    assert error<=1,error
    exe.unlink()
    evidence=json.loads((out/"compressor-evidence.json").read_bytes())
    source=out/"compressor-plugin.cir"
    checks="not available"
    if evidence["plugin_source_sha256"] is not None:
        assert digest(source)==evidence["plugin_source_sha256"]
        run([sys.executable,"scripts/check_compressor_plugin.py","--dpf",dpf,"--source",source,"--out",out/"native"])
        manifests=[json.loads(p.read_bytes()) for p in (out/"native").rglob("*.build.json")]
        assert any(m.get("source_sha256")==digest(source) and
                   m.get("generated_c99_sha256")==digest(out/"compressor.c") for m in manifests)
        checks="Linux CLAP/VST3 verified"
    elif require_plugin:
        raise RuntimeError("The candidate did not expose the required compressor plugin.")
    return {**evidence,"max_pcm_lsb":error,"plugin":checks}


def render_leveler_demo(out):
    # Audition both effects on the same authored take, not on a Nyquist probe.
    with wave.open(str(out/"compressor"/"dry.wav"),"rb") as source:
        samples=np.frombuffer(source.readframes(source.getnframes()),dtype="<i2").astype("<f4")/32768
    effect=out/"effect"
    (bundle,)=sorted((effect/"nominal"/"plugins").glob("*.clap"))
    rendered=effect/"leveler-clap-demo.f32"
    run([effect/"render-clap",bundle,"48000",rendered],input=samples.tobytes())
    wet=np.fromfile(rendered,dtype="<f4")
    assert wet.shape==samples.shape and np.isfinite(wet).all() and float(np.max(np.abs(wet-samples)))>.05
    pcm=np.rint(np.clip(wet,-1.,32767/32768)*32768).astype("<i2")
    demo=effect/"leveler-clap-demo.wav"
    with wave.open(str(demo),"wb") as sink:
        sink.setparams((1,2,48000,0,"NONE","not compressed"))
        sink.writeframes(pcm.tobytes())
    rendered.unlink()
    return {"demo_sha256":digest(demo),"frames":len(wet),"dry_take":"compressor/dry.wav"}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dpf",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True,help="new evidence directory")
    cli.add_argument("--require-compressor-plugin",action="store_true",
                     help="Fail if the tested candidate has no native compressor handoff.")
    cli.add_argument("--numeric-only",action="store_true",
                     help="Keep technical comparisons and PCM diagnostics but omit audition demos.")
    a=cli.parse_args()
    dpf,out=a.dpf.resolve(),a.out.resolve()
    if not sys.platform.startswith("linux"):
        cli.error("The native test hosts in this trial require Linux.")
    if a.out.is_symlink() or out.exists():
        cli.error("Choose a new output directory.")
    def git(*args):
        return run(["git",*args],capture_output=True,text=True).stdout.strip()
    if git("status","--porcelain"):
        cli.error("Use a clean checkout and an ignored or external output directory.")
    head=git("rev-parse","HEAD")
    out.mkdir()
    handoff=out/"browser-handoff"
    run([sys.executable,"scripts/check_plugin_handoff.py","--out",handoff])
    schmitt=handoff/"root"/"schmitt.cir"
    effect=handoff/"root"/"two-reservoir-leveler.cir"
    assert effect.read_bytes()==(ROOT/"fixtures/factory/two-reservoir-leveler.cir").read_bytes()
    synth=[sys.executable,"scripts/check_schmitt_plugin.py","--dpf",dpf,"--fixture",schmitt,"--out",out/"synth"]
    if a.numeric_only:
        synth.append("--numeric-only")
    run(synth)
    compressor=compressor_trial(out/"compressor",dpf,a.require_compressor_plugin)
    run([sys.executable,"scripts/check_leveler_plugin.py","--dpf",dpf,"--out",out/"effect"])
    effect_demo={} if a.numeric_only else render_leveler_demo(out)
    assert git("rev-parse","HEAD")==head and not git("status","--porcelain")
    files={str(p.relative_to(out)):digest(p) for p in sorted(out.rglob("*"))
           if p.is_file() and p.suffix in {".json",".cir",".c",".wav",".xml"} and not p.is_symlink()}
    record={"git_head":head,"git_tree":git("rev-parse","HEAD^{tree}"),
            "scope":"Clean source tree; real Studio downloads; Linux native test hosts; not physical or DAW qualification.",
            "synth":"Studio handoff, MIDI CLAP and compiled playable C99",
            "compressor":compressor,"effect":{"scope":"Studio handoff, mono 48 kHz CLAP/VST3 and C99; 44.1/96 kHz bypass",**effect_demo},
            "sha256":files}
    if a.numeric_only:
        record["numeric_only"]=True
        record["pcm_diagnostics"]=["compressor/dry.wav","compressor/processed.wav"]
    (out/"trial.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
    print("Three-circuit trial passed; see",out/"trial.json")


if __name__=="__main__":
    main()

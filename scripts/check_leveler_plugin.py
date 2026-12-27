"""Qualify local Linux CLAP and VST3 leveler builds against Studio's C99."""

import argparse
from ctypes import CDLL, POINTER, Structure, byref, c_double, c_int
from hashlib import sha256
from http.server import HTTPServer
import json
import math
import os
from pathlib import Path
import shlex
import subprocess
import sys
from threading import Thread
from urllib.request import Request, urlopen

import numpy as np
from pedalboard import load_plugin

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler
from scripts.build_plugin import build

RATE = 48000
FIXTURE = ROOT / "fixtures/factory/two-reservoir-leveler.cir"
ABS_TOL = 2e-7
RMS_TOL = 3e-8


class State(Structure):
    _fields_ = [(name,c_double) for name in ("fast","slow","a","b")]


def sha(data):
    return sha256(data).hexdigest()


def command(env, default):
    return shlex.split(os.environ.get(env, default))


def studio_manifest(server, raw):
    req = Request(f"http://127.0.0.1:{server.server_port}/circuit-graph", raw,
                  {"Content-Type":"text/plain"})
    with urlopen(req, timeout=15) as response:
        record = json.load(response)
    assert record["kind"] == "generated_leveler"
    assert record["source_sha256"] == sha(raw)
    return record


def make_oracle(work, generated_c):
    shared = work / "leveler-reference.so"
    subprocess.run([*command("CC","cc"),"-std=c99","-O2","-fno-fast-math","-shared","-fPIC",
                    generated_c,"-lm","-o",shared], check=True, timeout=60)
    library = CDLL(str(shared))
    library.leveler_init.argtypes = [POINTER(State),c_double]
    library.leveler_init.restype = c_int
    library.leveler_next.argtypes = [POINTER(State),c_double]
    library.leveler_next.restype = c_double

    def render(samples, *, wet=1., input_gain=1., output_gain=1.):
        # Feed the original C the exact float32 values seen at the
        # plugin input, after the wrapper gain. The core itself is double.
        samples = np.asarray(samples,dtype=np.float32)
        drive = samples*np.float32(input_gain)
        state = State()
        ref = byref(state)
        assert library.leveler_init(ref,RATE)
        values = np.fromiter((library.leveler_next(ref,float(x)) for x in drive),
                             dtype=np.float32,count=len(drive))
        output = (samples + np.float32(wet)*(values - samples))*np.float32(output_gain)
        return np.clip(output,-1,1)
    return render


def pair_signal():
    # For the nominal effect, construct equal-gain endpoints from two
    # different histories. The identical tail reveals its second memory.
    short,long = .09,.9
    peak = .9
    exposure = lambda t: 1.8*(-math.expm1(-t/.035)) + .85*(-math.expm1(-t/.65))
    reload_peak = peak*exposure(short)/exposure(long)
    probe = (.10*np.where(np.arange(RATE//2)%2,-1,1)).astype(np.float32)

    def create(duration, ratio):
        n = round(duration*RATE)
        level = ratio*np.where(np.arange(n)%2,-1,1)
        return np.r_[level,probe].astype("<f4"), n
    return create(short,peak),create(long,reload_peak)


def stats(actual, expected, *, abs_tol=ABS_TOL, rms_tol=RMS_TOL):
    assert actual.shape==expected.shape and np.isfinite(actual).all()
    delta = actual.astype(float) - expected.astype(float)
    maximum,rms = float(abs(delta).max()),float(np.sqrt(np.mean(delta**2)))
    assert maximum<=abs_tol and rms<=rms_tol,(maximum,rms)
    return {"max_f32_error":maximum,"rms_f32_error":rms}


def render_clap(host, bundle, rate, samples, output):
    subprocess.run([host,bundle,str(rate),output],input=samples.tobytes(),check=True,timeout=40)
    data=output.read_bytes()
    assert len(data)==samples.nbytes
    return np.frombuffer(data,dtype="<f4")


def run_profile(server, dpf, host, work, tag, raw):
    work.mkdir()
    deck=work/f"{tag}.cir"
    deck.write_bytes(raw)
    studio=studio_manifest(server,raw)
    bundle_dir=work/"plugins"
    name=build(deck,dpf,bundle_dir,leveler=True)
    c_file=bundle_dir/f"{name}.c"
    c_data=c_file.read_bytes()
    record=json.loads((bundle_dir/f"{name}.build.json").read_bytes())
    assert c_data==studio["c_source"].encode("ascii")
    assert record["source_sha256"]==studio["source_sha256"]==sha(raw)
    assert record["generated_c99_sha256"]==studio["c_sha256"]==sha(c_data)
    oracle = make_oracle(work,c_file)
    vst=load_plugin(str(bundle_dir/f"{name}.vst3"))
    clap=bundle_dir/f"{name}.clap"
    assert {"wet","input_gain","output_gain"} <= set(vst.parameters)
    results=[]
    tails=[]
    for label,(samples,start) in zip(("short","long"),pair_signal(),strict=True):
        expected = oracle(samples)
        actual = render_clap(host,clap,RATE,samples,work/f"{label}-clap.f32")
        hosted = np.asarray(vst(samples,RATE,buffer_size=113,reset=True),dtype=np.float32)
        assert np.max(abs(actual-samples))>.05
        assert np.max(abs(hosted-samples))>.05
        results.append({"case":label,"frames":len(samples),"clap":stats(actual,expected),
                        "vst3":stats(hosted,expected)})
        tails.append(actual[start:])
    assert np.array_equal(render_clap(host,clap,44100,samples,work/"clap-44.f32"),samples)
    assert np.array_equal(render_clap(host,clap,96000,samples,work/"clap-96.f32"),samples)
    assert np.array_equal(vst(samples,44100,reset=True),samples)
    assert np.array_equal(vst(samples,96000,reset=True),samples)
    # Let the host-delivered parameters finish the shared wrapper's
    # smoothing on silence; the C99 audio history remains at zero there.
    prepad = 8192
    settled = np.r_[np.zeros(prepad,dtype=np.float32),samples]
    vst.wet=0.0
    stats(np.asarray(vst(settled,RATE,reset=True))[prepad:],samples)
    vst.wet,vst.input_gain,vst.output_gain=.5,.75,.625
    gains=stats(np.asarray(vst(settled,RATE,buffer_size=127,reset=True),dtype=np.float32)[prepad:],
                oracle(samples,wet=.5,input_gain=.75,output_gain=.625),
                abs_tol=1e-5,rms_tol=3e-6)
    ph=np.abs(tails[0]/tails[1])
    recovery=[float(20*np.log10(ph[round(t*RATE)])) for t in (0,.1,.2)]
    if tag=="nominal":
        assert abs(recovery[0])<.001 and min(recovery[1:])>1.,recovery
    return {"profile":tag,"build":record,"measurements":results,"vst3_gain_mix":gains,
            "recovery_difference_db_at_0_100_200ms":recovery,
            "clap_and_vst3_bypass_44100_96000":"bit exact",
            "clap_reset_fresh_and_64_257_511_frame_partitions":"bit exact"},tails[1]


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dpf",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if not sys.platform.startswith("linux"):
        parser.error("This test host is qualified on Linux only.")
    out=args.out.resolve()
    out.mkdir(exist_ok=False)
    host=out/"render-clap"
    subprocess.run([*command("CXX","c++"),"-std=c++17","-Wall","-Wextra","-Werror",
                    "-I"+str(args.dpf.resolve()),ROOT/"plugins/render_clap_mono.cpp","-ldl","-o",host],
                   check=True,timeout=90)
    with HTTPServer(("127.0.0.1",0),ConverterHandler) as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            raw=FIXTURE.read_bytes()
            changed=raw.replace(b"650k",b"1meg")
            nominal,a=run_profile(server,args.dpf.resolve(),host,out/"nominal","nominal",raw)
            variant,b=run_profile(server,args.dpf.resolve(),host,out/"variant","variant",changed)
        finally:
            server.shutdown()
    assert nominal["build"]["plugin_identity_sha256"]!=variant["build"]["plugin_identity_sha256"]
    assert nominal["build"]["generated_c99_sha256"]!=variant["build"]["generated_c99_sha256"]
    difference=float(abs(a-b).max())
    assert difference>.001,difference
    report={"host_scope":"Linux headless CLAP loader and Pedalboard VST3; not a DAW session",
            "limits":{"max":ABS_TOL,"rms":RMS_TOL},"variant_separation":difference,
            "cases":[nominal,variant]}
    (out/"leveler-plugin-check.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))

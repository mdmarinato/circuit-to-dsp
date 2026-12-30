"""Compile a bounded Vult probe to a stand-alone native float32 host."""

from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "node_modules/.bin/vultc"
HARNESS = r"""
#include <cmath>
#include <cstdio>
#include <limits>
#include "circuit.h"
static_assert(std::numeric_limits<float>::is_iec559 &&
              std::numeric_limits<float>::digits == 24,
              "Native probe requires IEEE binary32 float.");
int main() {
  Circuit__ctx_type_0 ctx{};
  float x;
  while (std::scanf("%f", &x) == 1) {
    if (!std::isfinite(x)) return 1;
    float y = Circuit_filter_sample(ctx, x, 1.f);
    if (!std::isfinite(y)) return 1;
    std::printf("%.10g\n", y);
  }
  return 0;
}
"""


def digest(data):
    return sha256(data).hexdigest()


def series_nonimpulse_stimulus():
    """Frozen dyadic step and seeded integer noise with zero gaps and tail."""
    values=np.zeros(4096,dtype=float)
    values[32:544]=.125
    state=0x1a2b3c4d
    for index in range(1024,2048):
        state=(1664525*state+1013904223)&0xffffffff
        values[index]=(((state>>16)&0xffff)-32768)/262144.
    return values


def render_native(source, stimulus):
    """Execute the actual generated C++ with finite bounded input samples."""
    values=np.asarray(stimulus,dtype=float)
    if (values.ndim!=1 or not 1<=len(values)<=65536 or not np.isfinite(values).all()
            or np.max(np.abs(values))>1e6):
        raise ValueError("Native probe requires bounded finite one-dimensional stimulus.")
    compiler=shutil.which("c++")
    if not compiler or not COMPILER.is_file():
        raise ValueError("Native float32 probe requires C++ and the pinned Vult compiler.")
    compiler_version=subprocess.check_output([compiler,"--version"],text=True,timeout=10).splitlines()[0]
    with TemporaryDirectory(prefix="c2d-mna-native-") as tmp:
        folder=Path(tmp)
        (folder/"Circuit.vult").write_text(source)
        subprocess.run([str(COMPILER),"-samplerate","48000","-ccode","-o","circuit","Circuit.vult"],
                       cwd=folder,check=True,timeout=30,capture_output=True)
        (folder/"probe.cpp").write_text(HARNESS)
        subprocess.run([compiler,"-O2","-std=c++17","-ffp-contract=off",
                        "-I",str(ROOT/"plugins"),"circuit.cpp","probe.cpp","-o","probe"],
                       cwd=folder,check=True,timeout=30,capture_output=True)
        result=subprocess.check_output(["./probe"],cwd=folder,
                                       input="\n".join(format(v,".17g") for v in values)+"\n",
                                       text=True,timeout=20)
        # Parse each line separately so malformed or partial output cannot
        # silently become a shorter valid-looking array.
        audio=np.array([float(line) for line in result.splitlines()])
        if audio.shape!=values.shape or not np.isfinite(audio).all():
            raise ValueError("Incomplete or nonfinite native float32 output.")
        receipt={"target":"native C++17 IEEE binary32, FMA contraction off",
                 "compiler":compiler_version,
                 "generated_cpp_sha256":digest((folder/"circuit.cpp").read_bytes()),
                 "generated_header_sha256":digest((folder/"circuit.h").read_bytes()),
                 "harness_sha256":digest(HARNESS.encode())}
    return audio,receipt

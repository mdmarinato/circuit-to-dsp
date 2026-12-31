"""Build only the preregistered, non-product multirate diagnostic plugins."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from scripts import check_native_polyphase_host as native
from scripts import check_native_quantization_feedback as feedback
from scripts import check_nominal_rate_fidelity as rates
from scripts.build_plugin import DPF_REV, require_clean_guarded_dpf

SELECTIONS = (
    ("rc", "C", 48000, "ordinary", 1),
    ("higher_q_rlc", "L", 96000, "prewarp", 1),
    ("higher_q_rlc", "L", 192000, "prewarp", 1),
    ("higher_q_rlc", "R", 384000, "ordinary", 1),
    ("higher_q_rlc", "L", 192000, "prewarp", 2),
)
ROOT = Path(__file__).resolve().parents[1]
WRAPPER_SCHEMA = "diagnostic-abi-reset-v1"


def owned_sources(selection):
    if selection not in SELECTIONS:
        raise ValueError("Only preregistered diagnostic selection allowed.")
    name, output, rate, mode, channels = selection
    case = next(c for c in rates.population() if c.family == name and c.draw == 0)
    source = feedback.shaped_source(case, output, rate, mode, "all")
    host = feedback.host_harness(rate // 48000, "all")
    if host.count("int main(int argc,char**argv){") != 1:
        raise ValueError("Unexpected standalone host boundary.")
    host = host.split("int main(int argc,char**argv){",1)[0]
    identity = sha256((WRAPPER_SCHEMA+"\n"+str(selection)+"\n"+source+"\n"+host).encode()).hexdigest()
    plugin_name = "C2Diag"+identity[:12]
    return source, host, identity, plugin_name


def build(selection, dpf, work):
    source, host, identity, name = owned_sources(selection)
    family, output, rate, mode, channels = selection
    dpf = Path(dpf).resolve(); work = Path(work).resolve()
    if subprocess.check_output(["git","-C",dpf,"rev-parse","HEAD"], text=True).strip()!=DPF_REV:
        raise ValueError("Exact pinned DPF required.")
    require_clean_guarded_dpf(dpf)
    work.mkdir(parents=True,exist_ok=False)
    (work/"Circuit.vult").write_text(source)
    subprocess.run([str(native.COMPILER),"-samplerate",str(rate),"-ccode","-o","circuit","Circuit.vult"],
                   cwd=work,check=True,timeout=30)
    (work/"Host.hpp").write_text(host)
    shutil.copyfile(ROOT/"plugins/vultin.h",work/"vultin.h")
    (work/"DistrhoPluginInfo.h").write_text(f'''#pragma once
#define DISTRHO_PLUGIN_BRAND "Circuit2DSP diagnostic only"
#define DISTRHO_PLUGIN_NAME "{name}"
#define DISTRHO_PLUGIN_URI "https://github.com/mdmarinato/circuit-to-dsp#diagnostic-{identity}"
#define DISTRHO_PLUGIN_CLAP_ID "org.mdmarinato.circuit2dsp.diagnostic.{identity}"
#define DISTRHO_PLUGIN_HAS_UI 0
#define DISTRHO_PLUGIN_NUM_INPUTS {channels}
#define DISTRHO_PLUGIN_NUM_OUTPUTS {channels}
#define DISTRHO_PLUGIN_WANT_LATENCY 1
''')
    (work/"Processor.cpp").write_text(f'''#include "DistrhoPlugin.hpp"
#include "Host.hpp"
#include <algorithm>
START_NAMESPACE_DISTRHO
class DiagnosticPlugin final : public Plugin {{
    Host state[{channels}]{{}};
    bool supported=false;
public:
    DiagnosticPlugin() : Plugin(1,0,0) {{ setLatency(0); }}
    void initParameter(uint32_t index, Parameter& parameter) override {{
        if(index==0) parameter.initDesignation(kParameterDesignationReset);
    }}
    float getParameterValue(uint32_t) const override {{return 0.f;}}
    void setParameterValue(uint32_t index,float value) override {{
        if(index==0 && value>0.5f) clearState();
    }}
    void clearState() {{for(auto& s:state) s=Host{{}};}}
    const char* getLabel() const override {{return DISTRHO_PLUGIN_NAME;}}
    const char* getMaker() const override {{return DISTRHO_PLUGIN_BRAND;}}
    const char* getLicense() const override {{return "MIT";}}
    uint32_t getVersion() const override {{return d_version(0,0,1);}}
    int64_t getUniqueId() const override {{return {int(identity[:8],16)%0x70000000+0x10000000};}}
    void activate() override {{
        supported=getSampleRate()==48000.0;
        clearState();
        setLatency(supported?{64 if rate>48000 else 0}:0);
    }}
    void run(const float** inputs,float** outputs,uint32_t frames) override {{
        for(unsigned ch=0;ch<{channels};++ch) {{
            if(!supported) {{
                if(inputs[ch]!=outputs[ch]) std::copy_n(inputs[ch],frames,outputs[ch]);
                continue;
            }}
            for(uint32_t i=0;i<frames;++i) outputs[ch][i]=state[ch].process(inputs[ch][i],false);
        }}
    }}
}};
Plugin* createPlugin() {{return new DiagnosticPlugin();}}
END_NAMESPACE_DISTRHO
''')
    (work/"dpf").symlink_to(dpf,target_is_directory=True)
    (work/"Makefile").write_text(f'''NAME = {name}
FILES_DSP = Processor.cpp circuit.cpp
DPF_BUILD_DIR = obj
DPF_TARGET_DIR = bin
include dpf/Makefile.plugins.mk
BUILD_CXX_FLAGS += -fno-fast-math -ffp-contract=off -std=c++17
''')
    subprocess.run(["make","-j2","clap","vst3"],cwd=work,check=True,timeout=180)
    files={p.relative_to(work).as_posix():sha256(p.read_bytes()).hexdigest()
           for p in (work/"Circuit.vult",work/"Host.hpp",work/"Processor.cpp",work/"circuit.cpp",work/"circuit.h",
                     work/"Makefile",work/"DistrhoPluginInfo.h",work/"vultin.h",
                     *sorted((work/"bin").rglob("*.clap")),*sorted((work/"bin").rglob("*.so")))}
    receipt={"scope":"diagnostic only","selection":list(selection),"identity":identity,"name":name,
             "dpf_revision":DPF_REV,"wrapper_schema":WRAPPER_SCHEMA,
             "compiler":subprocess.check_output(["g++","--version"],text=True).splitlines()[0],
             "files":files}
    (work/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    return receipt


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dpf",required=True);p.add_argument("--out",required=True,type=Path)
    p.add_argument("--index",type=int,choices=range(len(SELECTIONS)),required=True)
    a=p.parse_args(); print(json.dumps(build(SELECTIONS[a.index],a.dpf,a.out),indent=2))

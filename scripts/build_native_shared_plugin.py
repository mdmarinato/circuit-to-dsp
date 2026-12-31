"""Build only the two preregistered diagnostic shared fan-out plugins."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from scripts import check_native_shared_observations as shared
from scripts import check_native_polyphase_host as native
from scripts import check_nominal_rate_fidelity as rates
from scripts.build_plugin import DPF_REV, require_clean_guarded_dpf

ROOT=Path(__file__).resolve().parents[1]
SELECTIONS=(("rc:0",192000),("higher_q_rlc:0",384000))
SCHEMA="diagnostic-shared-fanout-v1"


def owned_sources(selection):
    if selection not in SELECTIONS:
        raise ValueError("Only frozen shared diagnostic selections allowed.")
    case=next(c for c in rates.population() if c.name==selection[0])
    rate=selection[1]
    source=shared.shared_source(case,rate)
    host=shared.shared_harness(rate//48000,len(case.outputs))
    if host.count("int main(){")!=1 or host.count("static size_t calls=0;")!=1 or host.count("      ++calls;")!=1:
        raise ValueError("Unexpected standalone instrumentation boundary.")
    host=host.split("int main(){",1)[0].replace("static size_t calls=0;\n","").replace("      ++calls;\n","")
    identity=sha256((SCHEMA+"\n"+str(selection)+"\n"+source+"\n"+host).encode()).hexdigest()
    return case,source,host,identity,"C2DiagShared"+identity[:12]


def build(selection,dpf,work):
    return _build_owned(selection,dpf,work,owned_sources(selection),SCHEMA)


def _build_owned(selection,dpf,work,owned,schema):
    case,source,host,identity,name=owned
    rate=selection[1];outputs=len(case.outputs)
    dpf=Path(dpf).resolve();work=Path(work).resolve()
    if subprocess.check_output(["git","-C",dpf,"rev-parse","HEAD"],text=True).strip()!=DPF_REV:
        raise ValueError("Exact pinned SDK required.")
    require_clean_guarded_dpf(dpf)
    work.mkdir(parents=True,exist_ok=False)
    (work/"Circuit.vult").write_text(source)
    subprocess.run([str(native.COMPILER),"-samplerate",str(rate),"-ccode","-o","circuit","Circuit.vult"],
                   cwd=work,check=True,timeout=30)
    (work/"Host.hpp").write_text(host)
    shutil.copyfile(ROOT/"plugins/vultin.h",work/"vultin.h")
    (work/"DistrhoPluginInfo.h").write_text(f'''#pragma once
#define DISTRHO_PLUGIN_BRAND "Circuit2DSP shared diagnostic only"
#define DISTRHO_PLUGIN_NAME "{name}"
#define DISTRHO_PLUGIN_URI "https://github.com/mdmarinato/circuit-to-dsp#shared-diagnostic-{identity}"
#define DISTRHO_PLUGIN_CLAP_ID "org.mdmarinato.circuit2dsp.shared.{identity}"
#define DISTRHO_PLUGIN_HAS_UI 0
#define DISTRHO_PLUGIN_NUM_INPUTS 1
#define DISTRHO_PLUGIN_NUM_OUTPUTS {outputs}
#define DISTRHO_PLUGIN_WANT_LATENCY 1
''')
    (work/"Processor.cpp").write_text(f'''#include "DistrhoPlugin.hpp"
#include "Host.hpp"
START_NAMESPACE_DISTRHO
class DiagnosticPlugin final : public Plugin {{
    Host state{{}};
    bool supported=false;
public:
    DiagnosticPlugin() : Plugin(1,0,0) {{setLatency(0);}}
    void initParameter(uint32_t index,Parameter& p) override {{
        if(index==0)p.initDesignation(kParameterDesignationReset);
    }}
    float getParameterValue(uint32_t) const override {{return 0.f;}}
    void setParameterValue(uint32_t index,float value) override {{
        if(index==0&&value>0.5f)state=Host{{}};
    }}
    const char* getLabel() const override {{return DISTRHO_PLUGIN_NAME;}}
    const char* getMaker() const override {{return DISTRHO_PLUGIN_BRAND;}}
    const char* getLicense() const override {{return "MIT";}}
    uint32_t getVersion() const override {{return d_version(0,0,1);}}
    int64_t getUniqueId() const override {{return {int(identity[:8],16)%0x70000000+0x10000000};}}
    void activate() override {{
        supported=getSampleRate()==48000.0;
        state=Host{{}};
        setLatency(supported?64:0);
    }}
    void run(const float** inputs,float** outputs,uint32_t frames) override {{
        for(uint32_t i=0;i<frames;++i){{
            const float x=inputs[0][i];
            if(!supported){{
                outputs[0][i]=x;
                for(unsigned c=1;c<{outputs};++c)outputs[c][i]=0.f;
                continue;
            }}
            const auto y=state.process(x);
            for(unsigned c=0;c<{outputs};++c)outputs[c][i]=y[c];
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
    receipt={"scope":"shared diagnostic only","selection":list(selection),"output_order":list(case.outputs),
             "identity":identity,"name":name,"dpf_revision":DPF_REV,"wrapper_schema":schema,
             "compiler":subprocess.check_output(["g++","--version"],text=True).splitlines()[0],"files":files}
    (work/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    return receipt


def validate(selection,folder,receipt):
    return _validate_owned(selection,folder,receipt,owned_sources(selection),SCHEMA)


def _validate_owned(selection,folder,receipt,owned,schema):
    case,source,host,identity,name=owned
    if (receipt["identity"]!=identity or receipt["selection"]!=list(selection) or receipt["name"]!=name or
        receipt["scope"]!="shared diagnostic only" or receipt["output_order"]!=list(case.outputs) or
        receipt["wrapper_schema"]!=schema or receipt["dpf_revision"]!=DPF_REV):
        raise ValueError("Owned shared receipt differs.")
    for rel,digest in receipt["files"].items():
        p=folder/rel
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(folder.resolve()) or sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError("Owned shared artifact differs.")
    if receipt["files"]["Circuit.vult"]!=sha256(source.encode()).hexdigest() or receipt["files"]["Host.hpp"]!=sha256(host.encode()).hexdigest():
        raise ValueError("Shared source or extracted host identity mismatch.")
    result={}
    for abi,pattern in (("clap","*.clap"),("vst3","*.so")):
        matches=sorted((folder/"bin").rglob(pattern))
        if len(matches)!=1 or matches[0].stem!=name or str(matches[0].relative_to(folder)) not in receipt["files"]:
            raise ValueError("Expected one owned shared binary per ABI.")
        result[abi]=matches[0]
    return result

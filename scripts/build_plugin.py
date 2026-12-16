"""Build mono VST3, CLAP and LADSPA effects from a trusted local Studio export."""

import argparse
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DPF_REV = "4238e1c7f0351bbe488d79f0899c540543ac7583"


def generate(source, work):
    """Use fixed compilation paths and derive the plugin identity from its source."""
    raw = source.read_bytes()
    key = sha256(raw).hexdigest()
    label = re.sub("[^a-zA-Z0-9]", "", source.stem)[:25] or "Effect"
    name = "C2" + label + key[:8]
    (work / "Circuit.vult").write_bytes(raw)
    compiler = ROOT / "node_modules/.bin/vultc"
    subprocess.run(
        [compiler, "-ccode", "-samplerate", "48000", "-o", "circuit", "Circuit.vult"],
        cwd=work,
        check=True,
        timeout=60,
    )
    # Vult 0.4.15 leaves array fields uninitialized in local C++ contexts.
    for filename in ("circuit.h", "circuit.cpp"):
        file = work / filename
        file.write_text(re.sub(r"(Circuit__ctx_type_\d+ _ctx);", r"\1{};", file.read_text()))
    header = (work / "circuit.h").read_text()
    stateful = "Circuit_process_type" in header
    if not re.search(r"float Circuit_process\((?:Circuit__ctx_type_\d+ &_ctx, )?float \w+\)", header):
        raise ValueError("Export a mono Circuit2DSP Vult process with one real input.")
    (work / "DistrhoPluginInfo.h").write_text(f"""#pragma once
#define DISTRHO_PLUGIN_BRAND "Circuit2DSP"
#define DISTRHO_PLUGIN_NAME "{name}"
#define DISTRHO_PLUGIN_URI "https://github.com/mdmarinato/circuit2dsp#{name}"
#define DISTRHO_PLUGIN_CLAP_ID "org.mdmarinato.circuit2dsp.{name}"
#define DISTRHO_PLUGIN_HAS_UI 0
#define DISTRHO_PLUGIN_NUM_INPUTS 1
#define DISTRHO_PLUGIN_NUM_OUTPUTS 1
#define CIRCUIT_ID {int(key[:8], 16) % 0x70000000 + 0x10000000}
#define CIRCUIT_HAS_STATE {int(stateful)}
""")
    for file in ("Processor.cpp", "vultin.h"):
        shutil.copyfile(ROOT / "plugins" / file, work / file)
    (work / "Makefile").write_text(f"""NAME = {name}
FILES_DSP = Processor.cpp circuit.cpp
DPF_BUILD_DIR = obj
DPF_TARGET_DIR = bin
include dpf/Makefile.plugins.mk
BUILD_CXX_FLAGS += -fno-fast-math
""")
    return name


def build(source, dpf, output):
    if not (dpf / "Makefile.plugins.mk").is_file():
        raise ValueError(f"Supply --dpf with a DPF checkout at {DPF_REV}.")
    revision = subprocess.check_output(["git", "-C", dpf, "rev-parse", "HEAD"], text=True).strip()
    if revision != DPF_REV:
        raise ValueError(f"Use DPF revision {DPF_REV}.")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as folder:
        work = Path(folder)
        name = generate(source, work)
        (work / "dpf").symlink_to(dpf.resolve(), target_is_directory=True)
        subprocess.run(["make", "-j2", "vst3", "clap", "ladspa"], check=True, cwd=work)
        for artifact in (work / "bin").iterdir():
            if artifact.is_dir():
                shutil.copytree(artifact, output / artifact.name, dirs_exist_ok=True)
            else:
                shutil.copy2(artifact, output)
        shutil.copyfile(dpf / "LICENSE", output / "DPF-LICENSE.txt")
        print(f"Built {name} in {output}. Use a 48 kHz session.")
        return name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--dpf", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "build/plugins")
    args = parser.parse_args()
    try:
        build(args.source, args.dpf, args.output)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Plugin build failed: {error}\n")

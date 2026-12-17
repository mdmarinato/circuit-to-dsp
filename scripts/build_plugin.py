"""Build mono or stereo VST3, CLAP and LADSPA effects from a trusted local Studio export."""

import argparse
from hashlib import sha256
from pathlib import Path
import os
import re
import sys
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DPF_REV = "4238e1c7f0351bbe488d79f0899c540543ac7583"


def generate(source, work, stereo=False, editor=False):
    """Use fixed compilation paths and derive the plugin identity from its source."""
    raw = source.read_bytes()
    key = sha256(raw + (b"\x00stereo" if stereo else b"")).hexdigest()
    label = re.sub("[^a-zA-Z0-9]", "", source.stem)[:25] or "Effect"
    name = "C2" + label + key[:8]
    (work / "Circuit.vult").write_bytes(raw)
    compiler = ROOT / "node_modules/vult/vultc.js"
    subprocess.run(
        ["node", compiler, "-ccode", "-samplerate", "48000", "-o", "circuit", "Circuit.vult"],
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
#define DISTRHO_PLUGIN_HAS_UI {int(editor)}
#define DISTRHO_UI_USE_NANOVG {int(editor)}
#define DISTRHO_UI_FILE_BROWSER 0
#define DISTRHO_UI_DEFAULT_WIDTH 440
#define DISTRHO_UI_DEFAULT_HEIGHT 256
#define DISTRHO_PLUGIN_NUM_INPUTS {2 if stereo else 1}
#define DISTRHO_PLUGIN_NUM_OUTPUTS {2 if stereo else 1}
#define CIRCUIT_ID {int(key[:8], 16) % 0x70000000 + 0x10000000}
#define CIRCUIT_HAS_STATE {int(stateful)}
""")
    for file in ("Processor.cpp", "vultin.h", "Editor.cpp"):
        shutil.copyfile(ROOT / "plugins" / file, work / file)
    (work / "Makefile").write_text(f"""NAME = {name}
FILES_DSP = Processor.cpp circuit.cpp
FILES_UI = {"Editor.cpp" if editor else ""}
DPF_BUILD_DIR = obj
DPF_TARGET_DIR = bin
include dpf/Makefile.plugins.mk
BUILD_CXX_FLAGS += -fno-fast-math
ifeq ($(OS),Windows_NT)
LINK_FLAGS += -static -static-libgcc -static-libstdc++
endif
""")
    return name


def build(source, dpf, output, stereo=False, editor=False):
    if not (dpf / "Makefile.plugins.mk").is_file():
        raise ValueError(f"Supply --dpf with a DPF checkout at {DPF_REV}.")
    revision = subprocess.check_output(["git", "-C", dpf, "rev-parse", "HEAD"], text=True).strip()
    if revision != DPF_REV:
        raise ValueError(f"Use DPF revision {DPF_REV}.")
    if editor and not (dpf / "dgl/src/pugl-upstream/include").is_dir():
        raise ValueError("Initialize the DPF pugl submodule before building the editor.")
    if editor and sys.platform.startswith("linux"):
        # DPF can silently produce a headless plugin when X11 is undetected.
        pkg_config = os.environ.get("PKG_CONFIG") or "pkg-config"
        if not shutil.which(pkg_config) or subprocess.run(
            [pkg_config, "--exists", "gl", "x11"]
        ).returncode:
            raise ValueError("Linux editors require pkg-config, OpenGL and X11 development files.")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as folder:
        work = Path(folder)
        name = generate(source, work, stereo, editor)
        if os.name == "nt":
            shutil.copytree(dpf, work / "dpf", ignore=shutil.ignore_patterns(".git", "build", "bin"))
        else:
            (work / "dpf").symlink_to(dpf.resolve(), target_is_directory=True)
        formats = ["vst3", "clap"]
        if sys.platform.startswith("linux"):
            formats.append("ladspa")
        subprocess.run([os.environ.get("MAKE", "make"), "-j2", *formats], check=True, cwd=work)
        for suffix in (".vst3", ".clap"):
            if not (work / "bin" / (name + suffix)).exists():
                raise ValueError("Build did not produce " + suffix)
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
    parser.add_argument("--stereo", action="store_true", help="Use independent left and right circuits.")
    parser.add_argument("--editor", action="store_true", help="Embed the NanoVG gain and mix editor.")
    args = parser.parse_args()
    try:
        build(args.source, args.dpf, args.output, args.stereo, args.editor)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Plugin build failed: {error}\n")

"""Build VST3, CLAP and LADSPA effects or a CLAP instrument from a trusted local Studio model."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import os
import re
import sys
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DPF_REV = "4238e1c7f0351bbe488d79f0899c540543ac7583"
sys.path.insert(0, str(ROOT))
from circuit2vult.compressor_factory import (COMPRESSOR_STATE_DECLARATION,
                                            compile_compressor, emit_compressor_c)
from circuit2vult.memory_factory import (LEVELER_STATE_DECLARATION, MAX_BYTES,
                                       compile_leveler, emit_leveler_c)


def prepare_vult(raw, work):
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
    return stateful


def read_leveler_circuit(source):
    if source.suffix.lower() != ".cir":
        raise ValueError("Supply a two-reservoir leveler .cir file, not C or Vult source.")
    with source.open("rb") as file:
        return file.read(MAX_BYTES + 1)


def prepare_leveler(raw, work):
    # The only native C here comes from the bounded, literal recognizer
    # used by Studio. No user-provided C or external SPICE model is built.
    model = compile_leveler(raw)
    code = emit_leveler_c(model).encode("ascii")
    (work / "leveler-generated.c").write_bytes(code)
    # Use the same struct declaration as the emitted C99 translation unit.
    (work / "circuit.h").write_text(f"""#pragma once
extern "C" {{
{LEVELER_STATE_DECLARATION}
int leveler_init(Leveler* state, double rate);
double leveler_next(Leveler* state, double sample);
}}
using Circuit_process_type = Leveler;
inline void Circuit_process_init(Circuit_process_type& state) {{
    leveler_init(&state, 48000.0);
}}
inline float Circuit_process(Circuit_process_type& state, float sample) {{
    return static_cast<float>(leveler_next(&state, sample));
}}
""")
    return code


def prepare_compressor(source, work):
    if source.suffix.lower() != ".cir":
        raise ValueError("Supply a recognized feed-forward compressor .cir file, not C or Vult source.")
    with source.open("rb") as file:
        raw = file.read(MAX_BYTES + 1)
    model = compile_compressor(raw)
    code = emit_compressor_c(model).encode("ascii")
    (work / "compressor-generated.c").write_bytes(code)
    (work / "circuit.h").write_text(f"""#pragma once
extern "C" {{
{COMPRESSOR_STATE_DECLARATION}
int compressor_init(CompressorState* state, double rate);
double compressor_next(CompressorState* state, double sample);
}}
using Circuit_process_type = CompressorState;
inline void Circuit_process_init(Circuit_process_type& state) {{
    compressor_init(&state, 48000.0);
}}
inline float Circuit_process(Circuit_process_type& state, float sample) {{
    return static_cast<float>(compressor_next(&state, sample));
}}
""")
    return raw, code, model


def read_schmitt_artifacts(source):
    suffix = source.suffix.lower()
    if suffix not in {".cir", ".ctz", ".circuitjs"}:
        raise ValueError("Supply a recognized Schmitt .cir or CircuitJS export, not C or Vult.")
    with source.open("rb") as file:
        raw = file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Schmitt circuit exceeds the local source size limit.")
    if suffix == ".cir":
        from circuit2vult.synth_upload import synth_artifacts
        return synth_artifacts(raw)
    from circuit2vult.circuitjs_oscillator import oscillator_artifacts
    return oscillator_artifacts(raw, compressed=suffix == ".ctz")


def prepare_schmitt(source, work):
    artifacts = read_schmitt_artifacts(source)
    code = artifacts["voice_c_source"].encode("ascii")
    circuitjs = artifacts["kind"] == "generated_circuitjs_schmitt"
    prefix = b"circuit2dsp-circuitjs-audio2-clap-v1\x00" if circuitjs else b"circuit2dsp-schmitt-clap-v1\x00"
    key = sha256(prefix + bytes.fromhex(artifacts["source_sha256"]) + code).hexdigest()
    name = ("C2CircuitJS" if circuitjs else "C2Schmitt") + key[:12]
    (work / "schmitt-generated.c").write_bytes(code)
    (work / f"{name}.build.json").write_text(json.dumps({
        "schema_version": 1,
        "profile": artifacts["kind"],
        **({"voice_channel": "Audio 2", "decoded_sha256": artifacts["decoded_sha256"]} if circuitjs else {}),
        "plugin_name": name,
        "plugin_identity_sha256": key,
        "source_sha256": artifacts["source_sha256"],
        "generated_c99_sha256": artifacts["voice_c_sha256"],
        "fourier_f32le_sha256": artifacts["keyboard_sha256"],
        "dpf_revision": DPF_REV,
        "format": "clap",
        "audio_inputs": 0,
        "audio_outputs": 1,
        "midi_range": [48, 96],
        "rate_range_hz": [44100, 96000],
        "other_rates": "silence",
    }, indent=2) + "\n")
    (work / "DistrhoPluginInfo.h").write_text(f"""#pragma once
#define DISTRHO_PLUGIN_BRAND "Circuit2DSP"
#define DISTRHO_PLUGIN_NAME "{name}"
#define DISTRHO_PLUGIN_URI "https://github.com/mdmarinato/circuit2dsp#{name}"
#define DISTRHO_PLUGIN_CLAP_ID "org.mdmarinato.circuit2dsp.{name}"
#define DISTRHO_PLUGIN_HAS_UI 0
#define DISTRHO_PLUGIN_IS_SYNTH 1
#define DISTRHO_PLUGIN_WANT_MIDI_INPUT 1
#define DISTRHO_PLUGIN_NUM_INPUTS 0
#define DISTRHO_PLUGIN_NUM_OUTPUTS 1
#define CIRCUIT_ID {int(key[:8], 16) % 0x70000000 + 0x10000000}
""")
    for file in ("SchmittInstrument.cpp", "schmitt_midi.c"):
        shutil.copyfile(ROOT / "plugins" / file, work / file)
    (work / "Makefile").write_text(f"""NAME = {name}
FILES_DSP = SchmittInstrument.cpp schmitt_midi.c
DPF_BUILD_DIR = obj
DPF_TARGET_DIR = bin
include dpf/Makefile.plugins.mk
BUILD_CXX_FLAGS += -fno-fast-math
BUILD_C_FLAGS += -std=c99 -fno-fast-math
""")
    return name


BMC011_NOMINAL_SHA256 = "45a7a15c9d4b31291fed300a7312e477f5685fbfd2f645107765971766025c8a"


def prepare_bmc011_nominal(source, work):
    if source.suffix.lower() != ".vult":
        raise ValueError("Supply the audited nominal OUT BMC011 .vult file.")
    with source.open("rb") as file:
        raw = file.read(MAX_BYTES + 1)
    if sha256(raw).hexdigest() != BMC011_NOMINAL_SHA256:
        raise ValueError("This profile requires the exact nominal OUT BMC011 Vult source (50/200/600 kΩ).")
    # The pinned compiler only emits float or fixed point. This fixed audited
    # double-precision port is checked against Studio's compiled JS, not
    # against newly generated code. No code from the input file is executed.
    port = (ROOT / "plugins/Bmc011Nominal.cpp").read_bytes()
    source_digest = bytes.fromhex(BMC011_NOMINAL_SHA256)
    key = sha256(b"circuit2dsp-bmc011-nominal-out-mono-48k-v1\x00" + source_digest + port).hexdigest()
    name = "C2Bmc011Nominal" + key[:12]
    (work / "Bmc011Nominal.cpp").write_bytes(port)
    (work / f"{name}.build.json").write_text(json.dumps({
        "schema_version": 1,
        "profile": "bmc011_nominal_out",
        "plugin_name": name,
        "plugin_identity_sha256": key,
        "source_sha256": BMC011_NOMINAL_SHA256,
        "processor_cpp_sha256": sha256(port).hexdigest(),
        "dpf_revision": DPF_REV,
        "formats": ["clap", "vst3"],
        "channels": 1,
        "processing_rate_hz": 48000,
        "other_rates": "bypass",
        "input_volts_per_full_scale": 3,
        "output_volts_per_full_scale": 11,
        "probe": "OUT",
        "pot_ohms": [50000, 200000, 600000],
        "dc_coupled_model": True,
    }, indent=2) + "\n")
    (work / "DistrhoPluginInfo.h").write_text(f"""#pragma once
#define DISTRHO_PLUGIN_BRAND "Circuit2DSP"
#define DISTRHO_PLUGIN_NAME "{name}"
#define DISTRHO_PLUGIN_URI "https://github.com/mdmarinato/circuit2dsp#{name}"
#define DISTRHO_PLUGIN_CLAP_ID "org.mdmarinato.circuit2dsp.{name}"
#define DISTRHO_PLUGIN_HAS_UI 0
#define DISTRHO_PLUGIN_NUM_INPUTS 1
#define DISTRHO_PLUGIN_NUM_OUTPUTS 1
#define CIRCUIT_ID {int(key[:8], 16) % 0x70000000 + 0x10000000}
""")
    (work / "Makefile").write_text(f"""NAME = {name}
FILES_DSP = Bmc011Nominal.cpp
DPF_BUILD_DIR = obj
DPF_TARGET_DIR = bin
include dpf/Makefile.plugins.mk
BUILD_CXX_FLAGS += -fno-fast-math
""")
    return name


def generate(source, work, stereo=False, editor=False, *, leveler=False, compressor=False):
    """Use fixed compilation paths and derive the plugin identity from its source."""
    if leveler and compressor:
        raise ValueError("Choose one dynamics profile.")
    if compressor:
        if stereo or editor:
            raise ValueError("The generated compressor preview supports a headless mono build only.")
        raw, code, model = prepare_compressor(source, work)
        key = sha256(b"circuit2dsp-feed-forward-compressor-mono-48k-v1\x00" + sha256(raw).digest() + code).hexdigest()
        stateful, files = True, "Processor.cpp compressor-generated.c"
    elif leveler:
        if stereo or editor:
            raise ValueError("The generated leveler preview supports a headless mono build only.")
        raw = read_leveler_circuit(source)
        code = prepare_leveler(raw, work)
        key = sha256(b"circuit2dsp-leveler-mono-48k-v1\x00" + sha256(raw).digest() + code).hexdigest()
        stateful, files = True, "Processor.cpp leveler-generated.c"
    else:
        raw = source.read_bytes()
        key = sha256(raw + (b"\x00stereo" if stereo else b"")).hexdigest()
        stateful, files = prepare_vult(raw, work), "Processor.cpp circuit.cpp"
    label = re.sub("[^a-zA-Z0-9]", "", source.stem)[:25] or "Effect"
    name = "C2" + label + key[:8]
    if leveler or compressor:
        (work / f"{name}.build.json").write_text(json.dumps({
            "schema_version": 1,
            "profile": "feed_forward_compressor" if compressor else "two_reservoir_leveler",
            "plugin_name": name,
            "plugin_identity_sha256": key,
            "source_sha256": sha256(raw).hexdigest(),
            "generated_c99_sha256": sha256(code).hexdigest(),
            "dpf_revision": DPF_REV,
            "channels": 1,
            "processing_rate_hz": 48000,
            "other_rates": "bypass",
            **({
                "formats": ["clap", "vst3"],
                "detector": {
                    "attack_ms": model.attack_seconds * 1000,
                    "release_ms": model.release_seconds * 1000,
                    "threshold_volts": model.threshold_volts,
                    "ratio": model.ratio,
                },
                "parameters": {
                    "wet": {"min": 0, "max": 1, "default": 1},
                    "input_gain": {"min": 0, "max": 2, "default": 1},
                    "output_gain": {"min": 0, "max": 2, "default": 1},
                },
            } if compressor else {}),
        }, indent=2) + "\n")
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
FILES_DSP = {files}
FILES_UI = {"Editor.cpp" if editor else ""}
DPF_BUILD_DIR = obj
DPF_TARGET_DIR = bin
include dpf/Makefile.plugins.mk
BUILD_CXX_FLAGS += -fno-fast-math
{"BUILD_C_FLAGS += -std=c99 -fno-fast-math" if leveler or compressor else ""}
ifeq ($(OS),Windows_NT)
LINK_FLAGS += -static -static-libgcc -static-libstdc++
endif
""")
    return name


# Source-byte pin: this guard relies on the pinned parameter state framing and
# on DPF accepting the verified legacy state in one read.
DPF_CLAP_SHA256 = "63096f529e6a7e51dc3cd47255e92d7f4769852e7b5a19bf728f6ff506b3fb3a"


def require_clean_guarded_dpf(dpf):
    tracked = subprocess.check_output([
        "git", "-C", dpf, "status", "--porcelain=v1",
        "--untracked-files=no", "--ignore-submodules=none",
    ])
    if tracked:
        raise ValueError("Guarded CLAP builds require a DPF checkout with clean tracked files.")


def install_clap_state_guard(local_dpf):
    source = local_dpf / "distrho/src/DistrhoPluginCLAP.cpp"
    body = source.read_bytes()
    if sha256(body.replace(b"\r\n", b"\n")).hexdigest() != DPF_CLAP_SHA256:
        raise ValueError("CLAP state guard requires the unchanged pinned DPF implementation.")
    entry = b"    bool stateLoad(const clap_istream_t* const stream)"
    newline = b"\r\n" if b"\r\n" in body else b"\n"
    anchor = entry + newline + b"    {" + newline
    if body.count(anchor) != 1:
        raise ValueError("CLAP state guard insertion point did not match.")
    guard = (ROOT / "plugins/ClapStateGuard.inc").read_bytes().replace(b"\r\n", b"\n")
    source.write_bytes(body.replace(
        anchor, anchor.replace(entry, entry.replace(b"* const stream", b"* stream"))
        + guard.replace(b"\n", newline)))

def build(source, dpf, output, stereo=False, editor=False, *, leveler=False, schmitt=False, compressor=False,
          bmc011_nominal=False):
    if schmitt and (stereo or editor or leveler):
        raise ValueError("The Schmitt preview is a headless mono CLAP instrument.")
    if sum((leveler, schmitt, compressor, bmc011_nominal)) > 1:
        raise ValueError("Choose one generated plugin profile.")
    if leveler and (stereo or editor):
        raise ValueError("The generated leveler preview supports a headless mono build only.")
    if compressor and (stereo or editor):
        raise ValueError("The generated compressor preview supports a headless mono build only.")
    if bmc011_nominal and (stereo or editor):
        raise ValueError("The BMC011 nominal OUT profile supports a headless mono build only.")
    if not (dpf / "Makefile.plugins.mk").is_file():
        raise ValueError(f"Supply --dpf with a DPF checkout at {DPF_REV}.")
    revision = subprocess.check_output(["git", "-C", dpf, "rev-parse", "HEAD"], text=True).strip()
    if revision != DPF_REV:
        raise ValueError(f"Use DPF revision {DPF_REV}.")
    if schmitt or compressor:
        require_clean_guarded_dpf(dpf)
    if editor and not (dpf / "dgl/src/pugl-upstream/include").is_dir():
        raise ValueError("Initialize the DPF pugl submodule before building the editor.")
    if editor and sys.platform.startswith("linux"):
        # DPF can silently produce a headless plugin when X11 is undetected.
        pkg_config = os.environ.get("PKG_CONFIG") or "pkg-config"
        if not shutil.which(pkg_config) or subprocess.run(
            [pkg_config, "--exists", "gl", "x11"]
        ).returncode:
            raise ValueError("Linux editors require pkg-config, OpenGL and X11 development files.")
    with TemporaryDirectory() as folder:
        work = Path(folder)
        if schmitt:
            name = prepare_schmitt(source, work)
        elif bmc011_nominal:
            name = prepare_bmc011_nominal(source, work)
        else:
            name = generate(source, work, stereo, editor, leveler=leveler, compressor=compressor)
        if os.name == "nt" or schmitt or compressor:
            shutil.copytree(dpf, work / "dpf", ignore=shutil.ignore_patterns(".git", "build", "bin"))
        else:
            (work / "dpf").symlink_to(dpf.resolve(), target_is_directory=True)
        if schmitt or compressor:
            install_clap_state_guard(work / "dpf")
        formats = ["clap"] if schmitt else ["vst3", "clap"]
        if not (schmitt or compressor or bmc011_nominal) and sys.platform.startswith("linux"):
            formats.append("ladspa")
        subprocess.run([os.environ.get("MAKE", "make"), "-j2", *formats], check=True, cwd=work)
        for suffix in ((".clap",) if schmitt else (".vst3", ".clap")):
            if not (work / "bin" / (name + suffix)).exists():
                raise ValueError("Build did not produce " + suffix)
        output.mkdir(parents=True, exist_ok=True)
        for artifact in (work / "bin").iterdir():
            if artifact.is_dir():
                shutil.copytree(artifact, output / artifact.name, dirs_exist_ok=True)
            else:
                shutil.copy2(artifact, output)
        shutil.copyfile(dpf / "LICENSE", output / "DPF-LICENSE.txt")
        if leveler or compressor:
            generated = "compressor-generated.c" if compressor else "leveler-generated.c"
            shutil.copyfile(work / generated, output / f"{name}.c")
            shutil.copyfile(work / f"{name}.build.json", output / f"{name}.build.json")
        if schmitt:
            shutil.copyfile(work / "schmitt-generated.c", output / f"{name}.c")
            shutil.copyfile(work / f"{name}.build.json", output / f"{name}.build.json")
        if bmc011_nominal:
            shutil.copyfile(work / "Bmc011Nominal.cpp", output / f"{name}.cpp")
            shutil.copyfile(work / f"{name}.build.json", output / f"{name}.build.json")
        print(f"Built {name} in {output}." + ("" if schmitt else " Use a 48 kHz session."))
        return name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--dpf", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "build/plugins")
    parser.add_argument("--stereo", action="store_true", help="Use independent left and right circuits.")
    parser.add_argument("--editor", action="store_true", help="Embed the NanoVG gain and mix editor.")
    profiles = parser.add_mutually_exclusive_group()
    profiles.add_argument("--leveler", action="store_true",
                        help="Build the recognized two-reservoir leveler .cir as a headless mono effect.")
    profiles.add_argument("--schmitt", action="store_true",
                        help="Build a recognized Schmitt .cir or CircuitJS oscillator as a mono CLAP instrument.")
    profiles.add_argument("--compressor", action="store_true",
                          help="Build a recognized feed-forward compressor .cir as a headless mono effect.")
    profiles.add_argument("--bmc011-nominal", action="store_true",
                          help="Build the exact audited nominal BMC011 OUT as a mono CLAP/VST3 effect.")
    args = parser.parse_args()
    try:
        build(args.source, args.dpf, args.output, args.stereo, args.editor, leveler=args.leveler,
              schmitt=args.schmitt, compressor=args.compressor, bmc011_nominal=args.bmc011_nominal)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Plugin build failed: {error}\n")

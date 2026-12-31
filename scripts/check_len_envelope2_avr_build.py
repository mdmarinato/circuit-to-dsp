"""Reconstruct the original Envelope2 sketch with the historical official AVR core.

Manual recipe replay, not the author's actual IDE build or a physical test.
The original source is byte-bound and remains external; no binary is committed.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.check_len_envelope2_intake import HASHES, pinned

CORE_SHA = "de8a9b982477762d3d3e52fc2b682cdd8ff194dc3f1d46f4debdea6a01b33c14"
GCC_SHA = "bd8c37f6952a2130ac9ee32c53f6a660feb79bee8353c8e289eb60fdcefed91e"
MANIFEST_SHA = "0da781c610444d8ef234c148d518490c3d0563f1113dbd719f82069c02d1a796"
FIRMWARE = tuple(n for n in HASHES if n.startswith("firmware/Envelope2/"))
DEFINES = ["-mmcu=atmega328p", "-DF_CPU=16000000L", "-DARDUINO=10818",
           "-DARDUINO_AVR_UNO", "-DARDUINO_ARCH_AVR"]
C_FLAGS = "-c -g -Os -w -std=gnu11 -ffunction-sections -fdata-sections -MMD -flto -fno-fat-lto-objects".split()
CPP_FLAGS = "-c -g -Os -w -std=gnu++11 -fpermissive -fno-exceptions -ffunction-sections -fdata-sections -fno-threadsafe-statics -Wno-error=narrowing -MMD -flto".split()
S_FLAGS = "-c -g -x assembler-with-cpp -flto -MMD".split()
LINK_FLAGS = "-w -Os -g -flto -fuse-linker-plugin -Wl,--gc-sections -mmcu=atmega328p".split()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def bound(path, want):
    if path.is_symlink() or not path.is_file() or digest(path) != want:
        raise ValueError("Exact official input differs: " + path.name)


def run(args, **kw):
    return subprocess.check_output([str(v) for v in args], stderr=subprocess.PIPE,
                                   timeout=120, **kw)


def check_manifest(path):
    bound(path, MANIFEST_SHA)
    arduino = next(p for p in json.loads(path.read_bytes())["packages"] if p["name"] == "arduino")
    core = next(p for p in arduino["platforms"] if p["architecture"] == "avr")
    tool = next(t for t in arduino["tools"] if t["name"] == "avr-gcc")
    host = next(s for s in tool["systems"] if s["host"] == "x86_64-linux-gnu")
    if (core["version"], core["checksum"], tool["version"], host["checksum"]) != (
            "1.8.3", "SHA-256:" + CORE_SHA,
            "7.3.0-atmel3.6.1-arduino7", "SHA-256:" + GCC_SHA):
        raise ValueError("Historical bundled manifest differs.")


def build(directory, core, gcc, files):
    directory.mkdir()
    source = directory / "source"
    source.mkdir()
    for name in FIRMWARE:
        (source / Path(name).name).write_bytes(files[name])
    includes = ["-I" + str(p) for p in (
        core / "cores/arduino", core / "variants/standard", core / "libraries/SPI/src", source)]
    core_objects = []
    def compile_one(path, out, extra=()):
        compiler, flags = (("avr-g++", CPP_FLAGS) if path.suffix in (".cpp", ".ino")
                           else ("avr-gcc", C_FLAGS if path.suffix == ".c" else S_FLAGS))
        run([gcc / "bin" / compiler, *flags, *DEFINES, *includes, *extra, path, "-o", out])
    for path in sorted((core / "cores/arduino").iterdir()):
        if path.suffix in (".c", ".cpp", ".S"):
            out = directory / (path.name + ".o")
            compile_one(path, out)
            core_objects.append(out)
    archive = directory / "core.a"
    run([gcc / "bin/avr-gcc-ar", "rcs", archive, *core_objects])
    spi = directory / "SPI.o"
    compile_one(core / "libraries/SPI/src/SPI.cpp", spi)
    sketch = directory / "Envelope2.o"
    # Replay the IDE's Arduino.h injection without changing the original sketch.
    compile_one(source / "Envelope2.ino", sketch, ("-x", "c++", "-include", "Arduino.h"))
    elf = directory / "Envelope2.elf"
    run([gcc / "bin/avr-gcc", *LINK_FLAGS, "-o", elf, sketch, spi, archive,
         "-L" + str(directory), "-lm"])
    hexfile = directory / "Envelope2.hex"
    run([gcc / "bin/avr-objcopy", "-O", "ihex", "-R", ".eeprom", elf, hexfile])
    sizes = run([gcc / "bin/avr-size", "-A", elf]).decode()
    sections = {line.split()[0]: int(line.split()[1]) for line in sizes.splitlines()
                if line.startswith(".") and len(line.split()) >= 2}
    if any((source / Path(name).name).read_bytes() != files[name] for name in FIRMWARE):
        raise ValueError("Original firmware changed during build.")
    return elf.read_bytes(), hexfile.read_bytes(), sections, len(core_objects)


def measure(directory, core_archive, gcc_archive, manifest, elf_out=None):
    files = pinned(directory)
    if b"1.8.18" not in files["README.md"]:
        raise ValueError("Original toolchain baseline differs.")
    check_manifest(manifest)
    bound(core_archive, CORE_SHA)
    bound(gcc_archive, GCC_SHA)
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        core_root, gcc_root = tmp / "core", tmp / "gcc"
        for archive, root in ((core_archive, core_root), (gcc_archive, gcc_root)):
            root.mkdir()
            run(["tar", "-xjf", archive.resolve(), "--no-same-owner", "-C", root])
        core, gcc = core_root / "avr", gcc_root / "avr"
        version = run([gcc / "bin/avr-g++", "--version"]).decode().splitlines()[0]
        if version != "avr-g++ (GCC) 7.3.0":
            raise ValueError("Unexpected compiler identity.")
        first, flash, sizes, n = build(tmp / "a", core, gcc, files)
        second, flash2, sizes2, n2 = build(tmp / "b", core, gcc, files)
        # Debug paths in two independent workspaces need not be identical.
        if flash != flash2 or sizes != sizes2 or n != n2:
            raise ValueError("Independent loadable firmware repeat differs.")
        if not (0 < sizes[".text"] + sizes[".data"] <= 32256
                and 0 < sizes[".data"] + sizes.get(".bss", 0) <= 2048):
            raise ValueError("Uno memory bounds exceeded.")
        if elf_out is not None:
            with elf_out.open("xb") as f:
                f.write(first)
        return {"scope": "historical_official_AVR_recipe_reconstruction_compile_only",
                "original_firmware_sha256": {n: HASHES[n] for n in FIRMWARE},
                "official_manifest_sha256": MANIFEST_SHA, "core_archive_sha256": CORE_SHA,
                "gcc_archive_sha256": GCC_SHA, "compiler_version": version,
                "IDE_documented": "1.8.18", "core_version": "1.8.3",
                "board": "arduino:avr:uno", "MCU": "atmega328p", "frequency_hz": 16000000,
                "manual_recipe": True, "original_sketch_modified": False,
                "defines": DEFINES, "c_flags": C_FLAGS, "cpp_flags": CPP_FLAGS,
                "assembly_flags": S_FLAGS, "link_flags": LINK_FLAGS,
                "sketch_extra_flags": ["-x", "c++", "-include", "Arduino.h"],
                "core_objects": n, "sections": {k: sizes[k] for k in (".text", ".data", ".bss")},
                "flash_hex_sha256": sha256(flash).hexdigest(), "independent_flash_repeat_exact": True,
                "first_ELF_sha256": sha256(first).hexdigest(),
                "second_ELF_sha256": sha256(second).hexdigest(),
                "ELF_debug_path_repeat_exact": first == second, "author_binary_identity_verified": False,
                "AVR_execution_verified": False, "AVR_SPI_clock_verified": False,
                "AVR_interrupt_timing_verified": False, "physical_fidelity": "not_run",
                "whole_circuit_DSP_qualified": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("directory", "core-archive", "gcc-archive", "manifest"):
        p.add_argument("--" + k, type=Path, required=True)
    p.add_argument("--elf-out", type=Path)
    a = p.parse_args()
    print(json.dumps(measure(a.directory, a.core_archive, a.gcc_archive, a.manifest, a.elf_out),
                     sort_keys=True, separators=(",", ":"), allow_nan=False))

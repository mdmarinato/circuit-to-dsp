"""Observe one exact reconstructed AVR ELF in a pinned simavr idle scenario."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
ELF_SHA = "38bf26dbd8190aa7cef341ee0a0e7cf1cfa2ae98b4c8617b456de671f25cf2a5"
SIM_REV = "f44723e8c42431136d5b4de81f789ded56d7e8fa"
LIB_SHA = "5c21a8c63ca9ae2d40403db4dba4354edbab66fe74a3e59479974f9c2b29fa8f"
PATTERN = (("ldac", 1), ("cs", 0), ("spi", 144), ("spi", 0), ("cs", 1),
           ("cs", 0), ("spi", 16), ("spi", 0), ("cs", 1), ("ldac", 0))


def parse(raw):
    frames, pending, starts, ends, spi_ports = [], [], [], [], []
    active = None
    registers = None
    last = 0
    for line in raw.decode().splitlines():
        r = line.split(",")
        if r[0] == "registers":
            if registers is not None:
                raise ValueError("Duplicate register observation")
            registers = tuple(map(int, r[1:]))
            continue
        name = r[0]
        if name not in {"running", "pending", "spi", "cs", "ldac"}:
            continue
        _, tick, value, port = r
        tick, value, port = map(int, (tick, value, port))
        if tick < last:
            raise ValueError("Non-monotonic emulator trace")
        last = tick
        if name == "pending" and value == 1:
            pending.append(tick)
        elif name == "running":
            if value == 1 and active is None:
                active = []
                starts.append(tick)
            elif value == 0 and active is not None:
                if tuple(active) != PATTERN:
                    raise ValueError("Wrong SPI frame sequence")
                frames.append(tuple(active))
                ends.append(tick)
                active = None
            else:
                raise ValueError("Unpaired ISR event")
        elif name == "spi":
            if active is None or port & 5 != 1:
                raise ValueError("SPI outside selected DAC and inhibited latch")
            active.append((name, value))
            spi_ports.append(port)
        elif name in {"cs", "ldac"} and active is not None:
            active.append((name, value))
    if active is not None or not frames or registers != (1600000, 80, 1, 0, 9, 799):
        raise ValueError("Incomplete trace or unexpected register configuration")
    startup = [v for v in pending if v < starts[0]]
    pending = [v for v in pending if v >= starts[0]]
    if len(pending) != len(starts):
        raise ValueError("Pending/ISR observation count differs")
    intervals = [b - a for a, b in zip(pending, pending[1:])]
    latency = [b - a for a, b in zip(pending, starts)]
    if not intervals or not all(797 <= i <= 803 for i in intervals):
        raise ValueError("Observed Timer1 compare cadence differs")
    nominal = (pending[-1] - pending[0]) / len(intervals)
    if abs(nominal - 800) > 0.01 or any(x < 0 or x > 120 for x in latency):
        raise ValueError("Observed timing envelope differs")
    return {"complete_ISR_frames": len(frames), "SPI_bytes": len(spi_ports),
            "observed_idle_words": ["0x9000", "0x1000"],
            "SPI_port_values": dict(Counter(spi_ports)),
            "startup_pending_cycles": startup, "first_ISR_cycle": starts[0],
            "last_ISR_cycle": starts[-1], "pending_interval_cycles": dict(Counter(intervals)),
            "pending_to_running_cycles_min_max": [min(latency), max(latency)],
            "ISR_duration_cycles_min_max": [min(b-a for a,b in zip(starts,ends)),
                                             max(b-a for a,b in zip(starts,ends))],
            "nominal_compare_period_cycles": 800, "observed_mean_pending_interval_cycles": nominal,
            "SPCR": registers[1], "SPSR": registers[2], "TCCR1A": registers[3],
            "TCCR1B": registers[4], "OCR1A": registers[5],
            "derived_SPI_configuration_Hz": 8000000, "derived_timer_frequency_Hz": 20000}


def measure(elf, simavr):
    library = simavr / "simavr/obj-x86_64-linux-gnu/libsimavr.so.1"
    if sha256(elf.read_bytes()).hexdigest() != ELF_SHA or sha256(library.read_bytes()).hexdigest() != LIB_SHA:
        raise ValueError("Exact executable identity differs")
    rev = subprocess.check_output(["git", "-C", str(simavr), "rev-parse", "HEAD"]).decode().strip()
    if rev != SIM_REV or subprocess.check_output(["git", "-C", str(simavr), "diff", "HEAD", "--stat"]):
        raise ValueError("Pinned simulator source differs")
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / "probe"
        lib = library.parent
        subprocess.run(["gcc", "-O2", "-I" + str(simavr / "simavr/sim"),
                        str(ROOT / "scripts/len_envelope2_avr_idle_probe.c"), "-L" + str(lib),
                        "-Wl,-rpath," + str(lib), "-lsimavr", "-o", str(exe)], check=True, timeout=45)
        one = subprocess.check_output([str(exe), str(elf)], timeout=45)
        two = subprocess.check_output([str(exe), str(elf)], timeout=45)
    if one != two:
        raise ValueError("Emulated idle scenario repeat differs")
    observed = parse(one)
    swapped = one.replace(b",144,1\n", b",16,1\n", 1)
    wrong_clock = one.replace(b"registers,1600000,80,1,0,9,799", b"registers,1600000,80,1,0,9,399")
    for mutant in (swapped, wrong_clock):
        try:
            parse(mutant)
        except ValueError:
            pass
        else:
            raise ValueError("Negative control not rejected")
    return {"scope": "pinned_reconstructed_AVR_simavr_idle_peripheral_events",
            "exact_ELF_sha256": ELF_SHA, "simavr_revision": SIM_REV, "simavr_library_sha256": LIB_SHA,
            "harness_source_sha256": sha256((ROOT / "scripts/len_envelope2_avr_idle_probe.c").read_bytes()).hexdigest(),
            "raw_trace_sha256": sha256(one).hexdigest(), "repeat_exact": True,
            "swapped_word_and_wrong_compare_mutants_refused": True,
            "observations": observed, "emulated_clock_hz": 16000000,
            "ADC_input_mV": [500,500,500,500,2400,500], "synthetic_supply_mV": 5000,
            "gate_inputs": [0,0], "curve_pin_inputs": [1,1],
            "actual_physical_SCK_edges_measured": False, "active_ADSR_comparison_verified": False,
            "author_binary_identity_verified": False, "physical_fidelity": "not_run",
            "whole_circuit_DSP_qualified": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--elf", type=Path, required=True)
    p.add_argument("--simavr", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(measure(a.elf, a.simavr), sort_keys=True, separators=(",", ":"), allow_nan=False))

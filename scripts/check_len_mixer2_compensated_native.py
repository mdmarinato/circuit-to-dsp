"""Separate Vult ordered two-word reverse paths, no fit or gate changes."""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.sallen_precision import _OrderedPairSource, _guard_direct
from scripts.check_len_mixer2_nominal_discrete import qualified_candidates, FREQS, RATE, N
from scripts.check_len_mixer2_discrete import joint_source, verdict, sections, render
from scripts.check_len_mixer2_native_precision import capture
from scripts.check_len_mixer2_vendor_open import vendor_deck, source_review, model_bytes, TL074_SHA, translate_linear_poly, ac_responses, FRACTIONS


def pair_path(name, pair_sections):
    """Same two biquad sections; explicit ordered compensated state words."""
    builder = _OrderedPairSource()
    mem, updates = [], []
    x = ("x", "0.0")
    index = 0

    def prod(c, pair):
        nonlocal index
        index += 1
        return builder.product(index, float(c), *pair)

    def add(a, b):
        nonlocal index
        index += 1
        return builder.add(index, a, b)

    for j, (b, a) in enumerate(pair_sections):
        _guard_direct(-a[1], -a[2])
        d = (f"da{j}", f"dalo{j}")
        e = (f"db{j}", f"dblo{j}")
        mem.extend(d + e)
        y = add(prod(b[0], x), d)
        dn = add(add(prod(b[1], x), prod(-a[1], y)), e)
        en = add(prod(b[2], x), prod(-a[2], y))
        updates.extend(f"  {target} = {value};" for target, value in zip(d + e, dn + en))
        x = y
    return "\n".join([f"fun {name}(x:real):real {{"] +
                     [f"  mem {v};" for v in mem] +
                     builder.lines + updates + [f"  return {x[0]} + {x[1]};", "}"])


def compensated_source(fits, rail, q, patched):
    base = joint_source(fits, rail, q, patched, RATE)
    routes = [(driver, port) for driver in range(6) for port in ("out1", "out2")
              if (rail, tuple(q), patched, driver, port) in fits]
    if patched:
        return base
    helpers = []
    for i, (driver, port) in enumerate(routes):
        if driver < 3 or port != "out1":
            continue
        ss = sections(fits[(rail, tuple(q), patched, driver, port)], RATE)
        helpers.append(pair_path(f"reverse{i}", ss))
        lines = base.splitlines()
        kept, inserted = [], False
        for line in lines:
            if any(line.startswith(f"  mem d{i}{suffix}") for suffix in ("a0;", "b0;", "a1;", "b1;")):
                continue
            if line.startswith(f"  val q{i}_0 ="):
                if inserted:
                    raise ValueError("Duplicate reverse path.")
                kept.append(f"  val q{i}_1 = reverse{i}(x{driver});")
                inserted = True
                continue
            if line.startswith((f"  val q{i}_1 =", f"  d{i}a0 =", f"  d{i}b0 =", f"  d{i}a1 =", f"  d{i}b1 =")):
                continue
            kept.append(line)
        if not inserted:
            raise ValueError("Missing frozen reverse path.")
        base = "\n".join(kept) + "\n"
    if len(helpers) != 3:
        raise ValueError("Expected three reverse normal paths.")
    return "// Experimental ordered two-word reverse paths only.\n" + "\n".join(helpers) + "\n" + base


def measure(directory, model_path):
    if source_review(directory)["coverage"]["observed_contact_count"] != 226:
        raise ValueError("Original source topology differs.")
    fits = qualified_candidates()
    model = translate_linear_poly(model_bytes(model_path, TL074_SHA))
    cases = list(itertools.product((12, 15), FRACTIONS, (False, True)))
    actual = ac_responses({
        f"{i}-{drv}": vendor_deck(model, (True,)*6, patched, q, drv, rail)
        for i, (rail, q, patched) in enumerate(cases) for drv in range(6)},
        FREQS, probes=("out1", "out2"))
    angle = np.exp(-2j*np.pi*np.outer(np.asarray(FREQS)/RATE, np.arange(N)))
    rows, hosts = [], []
    for i, (rail, q, patched) in enumerate(cases):
        src = compensated_source(fits, rail, q, patched)
        oldsrc = joint_source(fits, rail, q, patched, RATE)
        js, _ = render(src)
        traces, hashes = capture(src, variants=("native_float",))
        old, _ = capture(oldsrc, variants=("native_float",))
        native = traces["native_float"]
        common = {"rail_v": rail, "pot_resistance_fractions": q, "output1_patched": patched}
        hosts.append({**common, "source_sha256": sha256(src.encode()).hexdigest(),
                      "ordinary_source_sha256": sha256(oldsrc.encode()).hexdigest(),
                      "native_generated_sha256": hashes["native_float"],
                      "max_JS_native_impulse_v": float(np.max(abs(js-native))),
                      "native_final64_v": float(np.max(abs(native[:, -64:, :]))),
                      "unchanged_paths_exact": all(np.array_equal(native[d,:,j], old["native_float"][d,:,j])
                           for d in range(6) for j in range(2) if patched or d < 3 or j != 0)})
        for drv in range(6):
            target = np.asarray(actual[f"{i}-{drv}"])
            for j, port in enumerate(("out1", "out2")):
                active = (rail, q, patched, drv, port) in fits
                for k, hz in enumerate(FREQS):
                    rows.append({**common, "driver": drv, "port": port, "active": active, "hz": hz,
                        "JS": verdict(angle[k]@js[drv,:,j], target[k,j], active),
                        "native": verdict(angle[k]@native[drv,:,j], target[k,j], active)})
    return {"scope": "experimental_reverse_only_ordered_two_word_vult_open_detector",
            "rate": RATE, "frequency_hz": FREQS, "impulse_samples": N, "transport": "exact_hexadecimal",
            "refit": False, "hosts": hosts, "observations": rows, "causal_host_qualified": False,
            "actual_detector_qualified": False, "whole_circuit_DSP_qualified": False, "physical_fidelity": "not_run"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--tl074", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(measure(a.directory, a.tl074), separators=(",", ":"), allow_nan=False))

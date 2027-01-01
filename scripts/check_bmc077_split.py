"""Two outputs per calibrated value, reconstructed in binary64 outside Vult."""
import json
from hashlib import sha256
from scripts.check_bmc077_compiled import SOURCE, LIMIT, render, bits


def measure():
    rows = []
    for lsb in (1/12, .0834):
        # The high part and every product through code 63 are exact in binary32.
        high = int(lsb*65536)/65536
        low = lsb-high
        source = SOURCE.replace("word*0.078125,word/12.0,word*0.0834",
                                f"word,word*{high:.16f},word*{low:.16f}")
        words = [*range(64), *range(63, -1, -1), 31, 32, 0, 63, 1]
        for host, output in render(source, [bits(i) for i in words], 6).items():
            if [x[0] for x in output] != words:
                raise ValueError("Code order changed")
            error = [abs(a+b-i*lsb) for i, a, b in output]
            rows.append({"lsb_v": lsb, "source_sha256": sha256(source.encode()).hexdigest(),
                         "host": host, "samples": len(error), "peak_v": max(error),
                         "passed": sum(e <= LIMIT for e in error),
                         "high_only_misses": sum(abs(a-i*lsb) > LIMIT for i, a, _ in output)})
    return {"rows": rows, "limit_v": LIMIT, "binary64_reconstruction_required": True,
            "single_float_refusals_resolved": False, "plugin_verified": False}


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2, allow_nan=False))

"""Exercise the pinned CA-72 source through guarded loopback Studio."""

import argparse
from contextlib import ExitStack
from http.server import HTTPServer
import os
from pathlib import Path
import subprocess
from threading import Thread
from unittest.mock import patch

from app import ConverterHandler

ROOT = Path(__file__).resolve().parents[1]
GUARDS = ("wave.open", "wave.Wave_write.__init__", "wave.Wave_read.__init__",
          "app.synth_artifacts", "app.timer_pair_artifacts",
          "app.ConverterHandler.reply_circuit_example", "circuit2vult.circuitjs_oscillator._preview")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path, help="original board1-vco.lib at the pinned revision")
    args = parser.parse_args()
    blocked = []

    def deny(*args, **kwargs):
        blocked.append("Unexpected media operation")
        raise AssertionError(blocked[-1])

    with ExitStack() as stack:
        for target in GUARDS:
            stack.enter_context(patch(target, side_effect=deny))
        server = stack.enter_context(HTTPServer(("127.0.0.1", 0), ConverterHandler))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            origin = f"http://127.0.0.1:{server.server_port}"
            env = {**os.environ, "C2DSP_BROWSER": "chromium",
                   "NODE_OPTIONS": '--require="' + str(ROOT / "scripts/numeric_factory_browser_guard.cjs") + '"'}
            subprocess.run(["node", "scripts/check_ca72_library_intake.cjs", str(args.library.resolve()),
                            origin + "/", origin + "/circuit2vult/"],
                           cwd=ROOT, env=env, check=True, timeout=90)
        finally:
            server.shutdown()
            thread.join()
        if blocked:
            raise AssertionError(f"Blocked media calls: {len(blocked)}")


if __name__ == "__main__":
    main()

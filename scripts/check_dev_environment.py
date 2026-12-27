"""Inventory local Circuit2DSP tools without installing or running product tests."""

import argparse
from importlib.util import find_spec
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
from circuit2dsp.spice_runtime import load_spice


def command(name):
    executable = shutil.which(name)
    return {"available": bool(executable), "path": executable}


def loopback():
    """Prove plain local IPv4 connect, not browser launch or control transport."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        with socket.create_connection(listener.getsockname(), timeout=2):
            pass



def unix_stream():
    """Check the host socket prerequisite without launching Chromium."""
    with TemporaryDirectory(prefix="c2d-dev-socket-") as scratch:
        address = str(Path(scratch) / "probe.sock")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as listener:
            listener.bind(address)
            listener.listen()
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(2)
                client.connect(address)


def probe(action):
    try:
        note = action()
    except (OSError, ImportError, subprocess.SubprocessError) as exc:
        return {"available": False, "detail": str(exc)}
    return {"available": True, **({"detail": note} if isinstance(note, str) else {})}


def vult_version(root):
    exe = root / "node_modules/.bin/vultc"
    return subprocess.run([exe, "-version"], cwd=root, capture_output=True, text=True,
                          check=True, timeout=5).stdout.strip()


def playwright_path(root):
    return subprocess.run(
        ["node", "-p", "require.resolve(process.env.PLAYWRIGHT_PACKAGE || 'playwright')"],
        cwd=root, capture_output=True, text=True, check=True, timeout=5,
    ).stdout.strip()


def inventory(root):
    commands = {name: command(name) for name in ("git", "node", "cc", "kicad-cli", "tesseract")}
    common_modules = ("numpy", "pdfplumber", "pypdfium2", "pdfminer", "PIL")
    packages = {name: find_spec(name) is not None for name in (*common_modules, "cv2")}
    common = all(packages[name] for name in common_modules)
    checks = {
        "vult_compiler": probe(lambda: vult_version(root)),
        "ngspice_library": probe(load_spice),
        "playwright_module": probe(lambda: playwright_path(root)),
        "ipv4_loopback": probe(loopback),
    }
    linux = sys.platform.startswith("linux")
    if linux:
        checks["unix_stream"] = probe(unix_stream)
    else:
        checks["unix_stream"] = {"available": None, "status": "not_applicable"}
    chromium = command(os.environ.get("CHROMIUM_PATH") or "/usr/bin/chromium")
    browser_missing = [name for name, ready in (
        ("chromium_executable", chromium["available"]),
        ("playwright_module", checks["playwright_module"]["available"]),
        ("ipv4_loopback", checks["ipv4_loopback"]["available"]),
        ("unix_stream", not linux or checks["unix_stream"]["available"]),
    ) if not ready]
    return {
        "scope": "environment_only",
        "commands": commands,
        "python_modules_found": packages,
        "checks": checks,
        "focused_prerequisites_observed": {
            "docs": commands["git"]["available"],
            "numeric": (common
                        and commands["cc"]["available"] and checks["vult_compiler"]["available"]
                        and checks["ngspice_library"]["available"]),
            "kicad": (common
                      and commands["kicad-cli"]["available"] and checks["vult_compiler"]["available"]
                      and checks["ngspice_library"]["available"] and checks["ipv4_loopback"]["available"]),
        },
        "chromium": {"executable": chromium, "missing_prerequisites": browser_missing,
                     "status": "blocked" if browser_missing else "launch_not_tested"},
        "product_tests": "not_run",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    print(json.dumps(inventory(ROOT), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

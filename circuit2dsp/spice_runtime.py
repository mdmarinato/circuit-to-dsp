"""Load ngspice. Only an explicit setup command can download the local fallback."""

import argparse
import ctypes
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import platform
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen


URL = "https://conda.anaconda.org/conda-forge/linux-64/ngspice-lib-38-h7017330_0.tar.bz2"
ARCHIVE = "ea788f38bbcc752f77f4c818fda0a1c5fbcd5c9a630465e63a4d37d095b35661"
LIBRARY = "3bfeb016a586db7c199fd2177c72c821977762e60fbd8fcc7bb94c660f82b827"
LOCAL = Path(sys.prefix) / "lib" / "circuit2dsp" / "ngspice-38.so"


def checked_library(path):
    if sha256(path.read_bytes()).hexdigest() != LIBRARY:
        raise OSError("The private ngspice library failed SHA-256 verification.")
    return ctypes.CDLL(str(path))


def load_spice():
    try:
        return ctypes.CDLL("libngspice.so.0")
    except OSError:
        if sys.prefix == sys.base_prefix or not LOCAL.is_file():
            raise
        return checked_library(LOCAL)


def prepare():
    """Prefer the installed library. Never install packages into the host OS."""
    try:
        load_spice()
        return
    except OSError:
        if LOCAL.exists() or sys.prefix == sys.base_prefix:
            raise
    if sys.platform != "linux" or platform.machine() != "x86_64":
        raise OSError("Install the system libngspice.so.0 for this architecture.")
    with urlopen(URL, timeout=30) as response:
        data = response.read(4 * 1024 * 1024)
    if sha256(data).hexdigest() != ARCHIVE:
        raise OSError("The ngspice archive failed SHA-256 verification.")
    LOCAL.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=LOCAL.parent) as directory:
        candidate = Path(directory) / LOCAL.name
        with tarfile.open(fileobj=BytesIO(data), mode="r:bz2") as archive:
            with archive.extractfile("lib/libngspice.so.0.0.5") as source:
                candidate.write_bytes(source.read())
        checked_library(candidate)
        candidate.replace(LOCAL)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prepare", action="store_true", help="Allow a verified private download on Linux x86-64."
    )
    if parser.parse_args().prepare:
        prepare()
    load_spice()
    print("ngspice library available.")

"""Verify an externally reviewed set of exact, local native source files.

A manifest is an independently established inventory, not a dependency parser.
Successful verification proves only possession of the listed source bytes.
"""
from hashlib import sha256
from pathlib import Path, PurePosixPath
import re


def read_native_bundle(directory, expected_files):
    if not isinstance(expected_files, dict) or not expected_files:
        raise ValueError("A nonempty reviewed source inventory is required.")
    root = Path(directory).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("A source directory is required.")
    verified = {}
    for name, expected in sorted(expected_files.items()):
        path = PurePosixPath(name)
        if (path.is_absolute() or ".." in path.parts or path.as_posix() != name
                or "\\" in name or not name.endswith(".kicad_sch")
                or not re.fullmatch(r"[a-f0-9]{64}", expected)):
            raise ValueError("Invalid source inventory entry.")
        candidate = root
        for part in path.parts:
            candidate = candidate / part
            if candidate.is_symlink():
                raise ValueError(f"Symlink in source inventory: {name}")
        if not candidate.is_file():
            raise ValueError(f"Missing expected source file: {name}")
        data = candidate.read_bytes()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Changed expected source file: {name}")
        verified[name] = data
    return verified


def verify_native_bundle(directory, expected_files):
    verified = read_native_bundle(directory, expected_files)
    return {"scope": "reviewed_native_inventory_only",
            "verified_file_count": len(verified), "verified_files": list(verified),
            "source_certified": False, "physical_fidelity": "not_run"}

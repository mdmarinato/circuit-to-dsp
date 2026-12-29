#!/usr/bin/env python3
"""Check the installed VPS Python requirements against a reviewed Git revision."""

from importlib import metadata
import re
import subprocess
import sys


MANIFEST = re.compile(r"requirements(?:-[A-Za-z0-9_.-]+)?\.txt")
PIN = re.compile(r"([A-Za-z0-9][A-Za-z0-9_.-]*)==([A-Za-z0-9][A-Za-z0-9_.+!-]*)")


def pinned_requirements(read, path="requirements-review.txt", active=()):
    """Follow local -r includes; fail closed on unrecognized requirement syntax."""
    if not MANIFEST.fullmatch(path) or path in active:
        raise ValueError(f"Invalid or recursive requirements include: {path}")
    for number, raw in enumerate(read(path).splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        include = re.fullmatch(r"(?:-r|--requirement)\s+(\S+)", line)
        if include:
            yield from pinned_requirements(read, include[1], (*active, path))
            continue
        pin = PIN.fullmatch(line)
        if not pin:
            raise ValueError(f"{path}:{number}: expected a pinned package or local requirements include")
        yield pin[1], pin[2]


def dependency_errors(requirements, installed_version=metadata.version):
    errors = []
    for name, wanted in requirements:
        try:
            actual = installed_version(name)
        except metadata.PackageNotFoundError:
            errors.append(f"Missing {name}=={wanted}")
            continue
        if actual != wanted:
            errors.append(f"{name}: installed {actual}, required {wanted}")
    return errors


def main(revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise SystemExit("Expected a full reviewed commit SHA.")

    def read(path):
        return subprocess.check_output(["git", "show", f"{revision}:{path}"], text=True)

    try:
        requirements = list(pinned_requirements(read))
    except (ValueError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Cannot check target Python requirements: {exc}") from exc
    errors = dependency_errors(requirements)
    if errors:
        raise SystemExit("Target Python requirements are not satisfied:\n  " + "\n  ".join(errors)
                         + "\nInstall the reviewed revision's pinned dependencies in .venv before retrying. "
                         "No checkout or restart was performed.")
    print("Target Python package pins satisfied.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: check_vps_requirements.py <40-character commit SHA>")
    main(sys.argv[1])

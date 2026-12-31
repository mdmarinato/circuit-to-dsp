"""Run existing Make verification with private, writable XDG directories."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
TARGETS=("unit-tests","verify")
XDG_DIRS={
    "XDG_CACHE_HOME":"cache",
    "XDG_CONFIG_HOME":"config",
    "XDG_DATA_HOME":"data",
    "XDG_STATE_HOME":"state",
}


@contextmanager
def isolated_environment(base=None):
    """No user configuration mutation; preserve all unrelated environment."""
    env=dict(os.environ if base is None else base)
    with TemporaryDirectory(prefix="c2d-checks-xdg-") as temp:
        for key,name in XDG_DIRS.items():
            path=Path(temp)/name
            path.mkdir(mode=0o700)
            env[key]=str(path)
        yield env


def run(target,*,python=sys.executable):
    if target not in TARGETS:
        raise ValueError("Select an existing verification target.")
    # Reuse the existing Make target without changing any tests, exit
    # codes, or pinned Python selection. The explicit isolated mode is
    # for self-contained offline fixtures, not user KiCad libraries.
    with isolated_environment() as env:
        result=subprocess.run(["make",f"PYTHON={shlex.quote(python)}",target],cwd=ROOT,env=env)
        return result.returncode


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target",choices=TARGETS,default="unit-tests",nargs="?")
    args=parser.parse_args()
    raise SystemExit(run(args.target))


if __name__=="__main__":
    main()

"""Verify a local source package against one exact committed Git tree."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tarfile
import zipfile


def check(package, source, replay_bytes):
    def git(*args):
        return subprocess.check_output(["git", "-C", source, *args], env={**os.environ, "TZ": "UTC"})

    def require(condition, problem):
        if not condition:
            raise ValueError(problem)

    commit = git("rev-parse", "HEAD").decode().strip()
    tree = git("rev-parse", commit + "^{tree}").decode().strip()
    version = json.loads(git("show", f"{commit}:package.json"))["version"]
    require(re.fullmatch(r"\d+\.\d+\.\d+(?:-rc\.[1-9][0-9]*)?", version), "Unexpected committed version.")
    stem = f"circuit2dsp-{version}"
    assets = (f"{stem}.tar.gz", f"{stem}.zip", "poc-00.html")
    complete = {*assets, "SHA256SUMS.txt"}
    require({p.name for p in package.iterdir()} == complete, "Unexpected package files.")
    require(all((package / name).is_file() and not (package / name).is_symlink() for name in complete),
            "Expected four regular package files.")
    hashes = {name: sha256((package / name).read_bytes()).hexdigest() for name in assets}
    manifest = (package / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    require(sorted(manifest) == sorted(f"{h}  {n}" for n, h in hashes.items()), "Package manifest mismatch.")
    require((package / "poc-00.html").read_bytes() == git("show", f"{commit}:web/monotron.html"),
            "Standalone POC mismatch.")
    expected = {}
    for record in git("ls-tree", "-r", "-z", commit).split(b"\0"):
        if record:
            metadata, name = record.split(b"\t", 1)
            mode, kind, oid = metadata.decode("ascii").split()
            require(kind == "blob" and mode in {"100644", "100755"}, "Unexpected nonregular tree entry.")
            expected[f"{stem}/{name.decode('utf-8')}"] = (mode == "100755", git("cat-file", "blob", oid))

    def verify_members(entries):
        seen, files = set(), set()
        for name, is_dir, regular, executable, size, read in entries:
            clean = name.rstrip("/")
            p = PurePosixPath(clean)
            require(str(p) == clean and ".." not in p.parts and p.parts and p.parts[0] == stem,
                    f"Unsafe archive path: {name}")
            require(clean not in seen, f"Duplicate archive path: {name}")
            seen.add(clean)
            if is_dir:
                require(any(key.startswith(clean + "/") for key in expected), f"Unexpected directory: {name}")
                continue
            require(regular and name in expected, f"Unexpected archive payload: {name}")
            wanted_exec, data = expected[name]
            require(executable == wanted_exec and size == len(data) and read() == data,
                    f"Archived bytes or executable bit differ: {name}")
            files.add(name)
        require(files == set(expected), "Missing archive payloads.")

    with tarfile.open(package / assets[0], "r:gz") as tar:
        verify_members((e.name, e.isdir(), e.isfile(), bool(e.mode & 0o111), e.size,
                        lambda e=e: tar.extractfile(e).read()) for e in tar)
    with zipfile.ZipFile(package / assets[1]) as archive:
        entries=archive.infolist()
        for entry in entries:
            kind=stat.S_IFMT(entry.external_attr >> 16)
            require(kind in (0, stat.S_IFDIR if entry.is_dir() else stat.S_IFREG),
                    f"Unexpected ZIP file type: {entry.filename}")
        verify_members((e.filename, e.is_dir(), True, bool((e.external_attr >> 16) & 0o111),
                        e.file_size, lambda e=e: archive.read(e)) for e in entries)
    if replay_bytes:
        for archive_format, name in zip(("tar.gz", "zip"), assets[:2], strict=True):
            recreated = git("archive", f"--format={archive_format}", f"--prefix={stem}/", commit)
            require(recreated == (package / name).read_bytes(), f"Git-archive byte replay differs: {name}")
    return {"commit": commit, "tree": tree, "files_per_archive": len(expected),
            "sha256": {**hashes, "SHA256SUMS.txt": sha256((package / "SHA256SUMS.txt").read_bytes()).hexdigest()},
            "git_archive_byte_replay": "matched" if replay_bytes else "not requested"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1],
                        help="Git checkout at the exact packaged commit")
    parser.add_argument("--reproduce", action="store_true", help="also compare fresh archives using local Git")
    args = parser.parse_args()
    try:
        print(json.dumps(check(args.package, args.source, args.reproduce), indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError, tarfile.TarError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))

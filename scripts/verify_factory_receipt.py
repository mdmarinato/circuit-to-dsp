"""Check local Factory v1 receipt integrity and expected scope, not authenticity."""
import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

from check_factory_release import BROWSER_CHECKS, CHECKS

ENGINES = {"none": [], "chromium": ["chromium"], "firefox": ["firefox"],
           "both": ["chromium", "firefox"]}
FIREFOX_EXCLUSIONS = {"generated_audio_ab", "loaded_divider"}
SCOPE = "factory profiles and authored/corroborated inputs only; not a stable release certification"
EXCLUDED = ["general camera/photo conversion", "hardware or plugin validation",
            "full catalog and third-party Monotron fixtures", "VPS/publication"]
RASTER_STAGES = {"pin_and_value_match_only", "pin_match_fields_require_review", "draft_unavailable"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def open_regular(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode), f"Not a regular file: {path.name}")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def parse_json(data):
    return json.loads(data, object_pairs_hook=unique_object, parse_constant=invalid_constant)


def read_json_bytes(stream):
    limit = 16 * 1024 * 1024
    data = stream.read(limit + 1)
    require(len(data) <= limit, "JSON evidence exceeds 16 MiB.")
    return data


def verify(directory, head, tree, browser):
    require(os.name == "posix" and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_NONBLOCK"),
            "Receipt verification requires POSIX with O_NOFOLLOW and O_NONBLOCK.")
    require(all(re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid) for oid in (head, tree))
            and len(head) == len(tree), "Specify full commit and tree object IDs.")
    require(directory.is_dir() and not directory.is_symlink(), "Expected a real evidence directory.")
    engines = ENGINES[browser]
    status = "passed" if engines else "software_only"
    names = [name for name, _ in CHECKS] + ["keyboard_startup", "dynamics_wav", "matrix"]
    browser_names = [f"{engine}_{name}" for engine in engines for name, _ in BROWSER_CHECKS
                     if engine != "firefox" or name not in FIREFOX_EXCLUSIONS]
    expected = [*names, "raster_probe_correctness", *browser_names, "source_identity"]
    artifacts = {f"{name}.log" for name in names + browser_names} | {"coverage.json"}
    require({path.name for path in directory.iterdir()} == artifacts | {"qualification.json"},
            "Evidence directory has missing or unexpected entries.")

    with open_regular(directory / "qualification.json") as stream:
        receipt = parse_json(read_json_bytes(stream))
    require(type(receipt) is dict and type(receipt.get("schema_version")) is int
            and receipt["schema_version"] == 1, "Expected Factory receipt schema v1.")
    require(receipt.get("scope") == SCOPE and receipt.get("excluded") == EXCLUDED, "Unexpected scope statement.")
    source = {"git_head": head, "git_tree": tree, "worktree_dirty": False}
    require(receipt.get("git_head") == head and receipt.get("git_tree") == tree
            and receipt.get("worktree_dirty") is False, "Receipt source identity does not match.")
    require(receipt.get("browser_requested") == browser and receipt.get("browser_engines_run") == engines
            and receipt.get("status") == status, "Receipt browser scope or status does not match.")

    rows = receipt.get("checks")
    require(type(rows) is list and all(type(row) is dict for row in rows)
            and [row.get("name") for row in rows] == expected, "Unexpected checks or ordering.")
    hashes = receipt.get("sha256")
    require(type(hashes) is dict and hashes.keys() == artifacts, "Unexpected artifact manifest.")
    coverage_data = None
    for name, digest in hashes.items():
        require(type(digest) is str and re.fullmatch(r"[0-9a-f]{64}", digest), f"Invalid SHA-256: {name}")
        with open_regular(directory / name) as stream:
            if name == "coverage.json":
                coverage_data = read_json_bytes(stream)
                actual = sha256(coverage_data).hexdigest()
            else:
                actual = file_digest(stream, "sha256").hexdigest()
            require(actual == digest, f"SHA-256 mismatch: {name}")

    for row in rows:
        name = row["name"]
        require(row.get("status") == "passed", f"Check did not pass: {name}")
        if name == "source_identity":
            for boundary in ("before", "after"):
                actual = row.get(boundary)
                require(type(actual) is dict and actual == source and actual["worktree_dirty"] is False,
                        f"Invalid source identity: {boundary}")
        elif name == "raster_probe_correctness":
            coverage = parse_json(coverage_data)
            require(type(coverage) is dict and type(coverage.get("rows")) is list, "Invalid coverage rows.")
            probes = []
            for case in coverage["rows"]:
                require(type(case) is dict, "Invalid coverage row.")
                if "local_ocr_probe" in case:
                    probe = case["local_ocr_probe"]
                    require(type(probe) is dict and type(probe.get("stage")) is str
                            and probe["stage"] in RASTER_STAGES, "Invalid raster probe stage.")
                    probes.append(probe["stage"])
            observed = row.get("observations")
            require(bool(probes) and type(observed) is dict
                    and all(type(count) is int for count in observed.values())
                    and observed == dict(Counter(probes)), "Raster observations do not match the coverage report.")
        else:
            require(type(row.get("exit")) is int and row["exit"] == 0
                    and row.get("log") == f"{name}.log", f"Unexpected exit or log: {name}")

    return {"integrity": "verified", "receipt_status": status, "browser_scope": browser,
            "checks": len(rows), "artifacts": len(artifacts), "authenticity": "not_verified"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--tree", required=True)
    parser.add_argument("--browser", required=True, choices=ENGINES)
    args = parser.parse_args()
    try:
        result = verify(args.directory, args.commit, args.tree, args.browser)
    except (OSError, ValueError) as exc:
        print(f"Factory receipt rejected: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

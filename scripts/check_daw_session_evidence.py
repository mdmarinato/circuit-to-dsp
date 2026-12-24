"""Validate a local DAW test receipt's structure and file hashes, not its claims."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

COMMON_CASES = {"scan", "render_reference", "repeat_reset", "save_reopen", "rate_boundary"}
PROFILE_CASES = {
    "fixed_effect": {"mono_routing", "bypass"},
    "controlled_effect": {"mono_routing", "bypass", "automation"},
    "stereo_editor_effect": {"stereo_routing", "bypass", "automation", "editor"},
    "midi_instrument": {"midi_routing", "note_lifecycle"},
}
HEX256 = re.compile(r"[0-9a-f]{64}")
OBJECT = re.compile(r"[0-9a-f]{40}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def keys(obj, expected, label):
    require(isinstance(obj, dict) and set(obj) == expected, f"Unexpected or missing {label} fields.")


def nonempty(obj, field):
    value = obj[field]
    require(isinstance(value, str) and 0 < len(value.strip()) <= 500,
            f"{field} must be nonempty text (at most 500 characters).")
    return value


def exact_hex(value, pattern, label):
    require(isinstance(value, str) and pattern.fullmatch(value), f"Invalid {label}.")


def no_duplicate_keys(items):
    result = {}
    for key, value in items:
        require(key not in result, f"Duplicate key: {key}")
        result[key] = value
    return result


def check_file(root, record):
    keys(record, {"path", "sha256"}, "file")
    path = nonempty(record, "path")
    digest = record["sha256"]
    exact_hex(digest, HEX256, "SHA-256")
    rel = PurePosixPath(path)
    require(rel.parts and rel.as_posix() == path and not rel.is_absolute()
            and ".." not in rel.parts and not any(c in path for c in ("\\", ":", "\x00")),
            "Use a clean relative evidence path.")
    actual = root
    for part in rel.parts:
        actual = actual / part
        require(not actual.is_symlink(), f"No symlinks allowed: {path}")
    require(actual.is_file(), f"Missing evidence file: {path}")
    with actual.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == digest,
                f"SHA-256 differs: {path}")
    return path


def check_receipt(receipt_path):
    root = receipt_path.parent.resolve()
    data = json.loads(receipt_path.read_text(), object_pairs_hook=no_duplicate_keys)
    keys(data, {"version", "kind", "git_head", "git_tree", "profile", "format",
                "host", "package", "cases"}, "receipt")
    require(type(data["version"]) is int and data["version"] == 1, "Unsupported receipt version.")
    require(data["kind"] == "daw_session", "Receipt must identify a DAW session, not a harness or scanner.")
    exact_hex(data["git_head"], OBJECT, "Git commit")
    exact_hex(data["git_tree"], OBJECT, "Git tree")
    profile = nonempty(data, "profile")
    require(profile in PROFILE_CASES, "Unsupported acceptance profile.")
    require(data["format"] in ("clap", "vst3"), "Select one tested format.")
    host = data["host"]
    keys(host, {"name", "version", "os", "architecture"}, "host")
    for field in host:
        nonempty(host, field)
    cases = data["cases"]
    keys(cases, COMMON_CASES | PROFILE_CASES[profile], "case")
    package = check_file(root, data["package"])
    for name, case in cases.items():
        keys(case, {"result", "evidence"}, name)
        require(case["result"] == "passed", f"Case not accepted: {name}")
        require(isinstance(case["evidence"], list) and case["evidence"], f"No evidence: {name}")
        for evidence in case["evidence"]:
            require(check_file(root, evidence) != package,
                    f"Package alone is not session evidence: {name}")
    return {"checked_cases": len(cases), "scope": "receipt shape and file hashes only",
            "git_head": data["git_head"], "profile": profile, "format": data["format"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(check_receipt(args.receipt), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Receipt rejected: {exc}\n")


if __name__ == "__main__":
    main()

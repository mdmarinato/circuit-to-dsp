"""Evaluate frozen unseen native-text cases against local intake, without repairing inputs."""
import argparse
import base64
import hashlib
from http.client import HTTPConnection
from http.server import HTTPServer
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from threading import Thread
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler

CODE_ARTIFACTS = {"c_source": "c_sha256", "voice_c_source": "voice_c_sha256"}
ARTIFACTS = {**CODE_ARTIFACTS, "wav": "wav_sha256", "dry_wav": "dry_wav_sha256"}
DSP_FIELDS = set(ARTIFACTS) | {
    "source", "kernel", "processed_wav", "plugin_source", "vult", "vult_source",
}
KINDS = {"synth", "compressor", "effect"}


def digest(value):
    return hashlib.sha256(value).hexdigest()


def freeze(manifest_path):
    raw = manifest_path.read_bytes()
    spec = json.loads(raw)
    parent = manifest_path.parent.resolve()
    cases = spec.get("cases")
    if (spec.get("schema_version") != 1 or not isinstance(cases, list) or not cases
            or not re.fullmatch(r"[0-9a-f]{40}", spec.get("preview_head", ""))):
        raise ValueError("Expected a frozen holdout manifest and full baseline revision.")
    seen_ids, seen_inputs, entries = set(), set(), []
    for row in cases:
        case_id, input_spec, expected = row["id"], row["input"], row["expected"]
        if not re.fullmatch(r"[a-z0-9-]+", case_id) or case_id in seen_ids:
            raise ValueError(f"Duplicate or invalid case ID: {case_id}")
        target = (parent / input_spec["file"]).resolve(strict=True)
        if not target.is_relative_to(parent) or input_spec.get("content_type") != "text/plain":
            raise ValueError(f"Only local manifested text fixtures are supported: {case_id}")
        data = target.read_bytes()
        data_sha = digest(data)
        if data_sha != input_spec["sha256"] or data_sha in seen_inputs or not 0 < len(data) <= 65536:
            raise ValueError(f"Changed, repeated or out-of-scope input: {case_id}")
        status = expected["status"]
        if status == 200:
            if (not isinstance(expected.get("kind"), str) or not expected.get("fields")
                    or not (set(expected.get("asset_fields", [])) & CODE_ARTIFACTS.keys())
                    or set(expected["asset_fields"]) - set(ARTIFACTS)
                    or expected.get("no_export")):
                raise ValueError(f"Positive must freeze a profile, numerical oracle and C99 artifact: {case_id}")
            for key, rule in expected["fields"].items():
                if (not re.fullmatch(r"[a-zA-Z0-9_.]+", key) or not math.isfinite(rule["value"])
                        or not math.isfinite(rule["absolute_tolerance"]) or rule["absolute_tolerance"] < 0):
                    raise ValueError(f"Invalid numerical oracle: {case_id}.{key}")
        elif status != 422 or expected.get("no_export") is not True:
            raise ValueError(f"Negative must freeze HTTP 422 and no export: {case_id}")
        seen_ids.add(case_id)
        seen_inputs.add(data_sha)
        entries.append((row, data, data_sha))
    return spec["preview_head"], digest(raw), entries


def post(address, path, data):
    conn = HTTPConnection(*address, timeout=150)
    try:
        conn.request("POST", path, data, {"Content-Type": "text/plain"})
        resp = conn.getresponse()
        body = resp.read()
        result = json.loads(body) if resp.headers.get_content_type() == "application/json" else {}
        return resp.status, result
    finally:
        conn.close()


def evaluate(address, row, data, input_sha, prefix=""):
    expected = row["expected"]
    start = time.monotonic()
    status, body = post(address, prefix + "/circuit-graph", data)
    reasons, oracle, hashes = [], {}, {}
    direct_status = None
    false_ready = False
    if status != expected["status"]:
        reasons.append("intake status mismatch")
    if expected.get("no_export"):
        direct_status, direct = post(address, prefix + "/convert", data)
        false_ready = (
            any(body.get(field) for field in DSP_FIELDS)
            or str(body.get("kind", "")).startswith("generated_")
            or 200 <= direct_status < 300
            or any(direct.get(field) for field in DSP_FIELDS)
        )
        if false_ready or direct_status not in (415, 422):
            reasons.append("negative must be explicitly blocked from export")
    elif status == 200:
        if body.get("kind") != expected["kind"] or body.get("source_sha256") != input_sha:
            reasons.append("profile or input digest mismatch")
        for path, rule in expected["fields"].items():
            actual = body
            for key in path.split("."):
                actual = actual.get(key) if isinstance(actual, dict) else None
            oracle[path] = actual
            if (type(actual) not in (float, int) or not math.isfinite(actual)
                    or abs(actual - rule["value"]) > rule["absolute_tolerance"]):
                reasons.append(f"oracle mismatch: {path}")
        for field in expected["asset_fields"]:
            source, claimed_sha = body.get(field), body.get(ARTIFACTS[field])
            if not isinstance(source, str) or not source:
                reasons.append(f"missing artifact: {field}")
                continue
            try:
                content = source.encode("ascii") if field in CODE_ARTIFACTS else base64.b64decode(source, validate=True)
            except ValueError:
                reasons.append(f"invalid artifact encoding: {field}")
                continue
            if digest(content) != claimed_sha:
                reasons.append(f"artifact digest mismatch: {field}")
                continue
            if field in CODE_ARTIFACTS:
                proc = subprocess.run([os.environ.get("CC", "cc"), "-std=c99", "-Wall", "-Wextra",
                                       "-Werror", "-pedantic", "-x", "c", "-fsyntax-only", "-"],
                                      input=content, capture_output=True, timeout=20)
                if proc.returncode:
                    reasons.append(f"C99 syntax check failed: {field}")
                    continue
            hashes[field] = claimed_sha
    return {
        "id": row["id"], "profile": row["profile"],
        "expected_status": expected["status"], "intake_status": status,
        "direct_convert_status": direct_status,
        "input_sha256": input_sha, "reported_input_sha256": body.get("source_sha256"),
        "numerical_observations": oracle, "verified_artifact_sha256": hashes,
        "passed": not reasons, "false_ready": bool(false_ready),
        "failures": reasons, "seconds": round(time.monotonic() - start, 6),
    }


def p90_seconds(rows):
    durations = sorted(r["seconds"] for r in rows)
    return durations[math.ceil(len(durations) * .9) - 1] if durations else None


def summary(results, independent_external_holdout=False):
    positive = [r for r in results if r["expected_status"] == 200]
    negative = [r for r in results if r["expected_status"] == 422]
    qualifying_positive = [r for r in positive if r["profile"] in KINDS]
    qualifying_negative = [r for r in negative if r["profile"] in KINDS]
    qualifying_passed = sum(r["passed"] for r in qualifying_positive)
    qualifying_p90 = p90_seconds(qualifying_positive)
    positive_by_kind = {
        kind: {"total": sum(r["profile"] == kind for r in positive),
               "passed": sum(r["profile"] == kind and r["passed"] for r in positive)}
        for kind in sorted(KINDS | {r["profile"] for r in positive})
    }
    positives_passed = sum(r["passed"] for r in positive)
    pilots_passed = all(r["passed"] for r in results)
    negatives_passed = all(r["passed"] and not r["false_ready"] for r in negative)
    return {
        "positive_count": len(positive), "negative_count": len(negative),
        "positives_passed": positives_passed, "positive_by_kind": positive_by_kind,
        "false_ready": sum(r["false_ready"] for r in negative),
        "positive_p90_seconds": p90_seconds(positive), "pilot_pass": pilots_passed,
        "qualifying_cohort": {
            "positive_count": len(qualifying_positive),
            "negative_count": len(qualifying_negative),
            "positives_passed": qualifying_passed,
            "positive_p90_seconds": qualifying_p90,
        },
        "full_gate_pass": (
            independent_external_holdout
            and len(qualifying_positive) >= 20 and len(qualifying_negative) >= 10
            and all(positive_by_kind[kind]["passed"] for kind in KINDS)
            and qualifying_passed / len(qualifying_positive) >= .90
            and negatives_passed and qualifying_p90 <= 120
        ),
    }


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--require-full-gate", action="store_true")
    parser.add_argument("--independent-external-holdout", action="store_true",
                        help="Use only with externally reviewed case selection and provenance; not synthetic pilot.")
    args = parser.parse_args()
    baseline, manifest_sha, frozen = freeze(args.manifest)
    head, tree, dirty = git("rev-parse", "HEAD"), git("rev-parse", "HEAD^{tree}"), bool(git("status", "--porcelain"))
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            results = [evaluate(server.server_address, *entry) for entry in frozen]
            prefixed = [evaluate(server.server_address, *entry, prefix="/circuit2vult") for entry in frozen]
        finally:
            server.shutdown()
    for a, b in zip(results, prefixed):
        stable_result = lambda row: {k: v for k, v in row.items() if k != "seconds"}
        if stable_result(a) != stable_result(b):
            a["passed"] = False
            a["failures"].append("mounted routes disagree")
        a["false_ready"] = a["false_ready"] or b["false_ready"]
        a["per_mount_seconds"] = {"/": a["seconds"], "/circuit2vult/": b["seconds"]}
        a["seconds"] = max(a["seconds"], b["seconds"])
    stable = (not dirty and git("rev-parse", "HEAD") == head and not git("status", "--porcelain"))
    metrics = summary(results, stable and args.independent_external_holdout)
    print(json.dumps({"scope": "Frozen native-text intake and C99 syntax only; not DAW or hardware",
                      "manifest_sha256": manifest_sha, "holdout_baseline": baseline,
                      "git_head": head, "git_tree": tree, "clean_tree": stable,
                      "results": results, **metrics}, indent=2))
    return 0 if metrics["full_gate_pass" if args.require_full_gate else "pilot_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())

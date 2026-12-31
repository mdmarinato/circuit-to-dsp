"""Export only an exact, reviewed native schematic inventory to inspect coverage."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from circuit2dsp.native_bundle import read_native_bundle
from circuit2dsp.native_hierarchy_source import verify_hierarchy_dependencies
from circuit2vult.kicad_hierarchy import audit_hierarchy_contact_coverage


def export_verified_hierarchy(directory, inventory, top):
    # Snapshot validated bytes before launching CAD, not a later re-read of source.
    sources = read_native_bundle(directory, inventory)
    dependencies = verify_hierarchy_dependencies(sources, top)
    with TemporaryDirectory() as tmp:
        sandbox = Path(tmp)
        for name, data in sources.items():
            path = sandbox / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        env = dict(os.environ)
        for key in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME"):
            path = sandbox / key
            path.mkdir()
            env[key] = str(path)
        proc = subprocess.run(["kicad-cli", "sch", "export", "netlist",
                               "--format", "kicadxml", "-o", "export.xml", str(sandbox / top)],
                              cwd=sandbox, env=env, capture_output=True, check=True, timeout=60)
        if proc.stdout.strip() or proc.stderr.strip():
            raise ValueError("CAD export emitted messages; review the source manually.")
        result = audit_hierarchy_contact_coverage((sandbox / "export.xml").read_bytes())
    if result["sheet_count"] != dependencies["declared_sheet_instances"]:
        raise ValueError("Export sheet count differs from native dependency instances.")
    return {"scope":"reviewed_inventory_export_only","verified_file_count":len(sources),
            "verified_sha256": dict(inventory), "root":top, "coverage":result,
            "native_dependencies": dependencies,
            "source_certified":False,"physical_fidelity":"not_run"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path,
                        help="Reviewed JSON containing root and expected_files SHA-256 mapping")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    print(json.dumps(export_verified_hierarchy(args.directory,manifest["expected_files"],
                                               manifest["root"]),indent=2))


if __name__ == "__main__":
    main()

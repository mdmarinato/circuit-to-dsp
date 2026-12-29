#!/usr/bin/env bash
set -euo pipefail

mode=${3:-}
if [[ ! ${1:-} =~ ^[0-9a-f]{40}$ || $# -gt 3 ||
      ( -n $mode && $mode != --dry-run && $mode != --public ) ]]; then
    printf 'Usage: %s <40-character commit SHA> [Git ref] [--dry-run|--public]\n' "$0" >&2
    exit 2
fi

revision=$1
ref=${2:-refs/heads/main}
git check-ref-format --allow-onelevel "$ref" || exit 2
service=circuit2vult.service
checkout=$(systemctl show "$service" --property=WorkingDirectory --value)
if [[ -z $checkout || ! -d $checkout ]]; then
    printf 'Set a valid WorkingDirectory for %s before deploying.\n' "$service" >&2
    exit 1
fi
cd "$checkout"
root=$(git rev-parse --show-toplevel)
if [[ ! $root -ef . ]]; then
    printf 'The service directory must be the root of its Git checkout.\n' >&2
    exit 1
fi
exec 9<"$(git rev-parse --git-dir)"
flock -n 9 || { printf 'Another deployment is running.\n' >&2; exit 1; }
changes=$(git status --porcelain)
if [[ -n $changes ]]; then
    printf 'The deployment checkout has local changes. Commit or stash them first.\n' >&2
    exit 1
fi

previous_revision=$(git rev-parse HEAD)
previous_branch=$(git symbolic-ref --quiet --short HEAD || true)
git fetch --no-tags -- origin "$ref"
if [[ $(git rev-parse "FETCH_HEAD^{commit}") != "$revision" ]]; then
    printf 'Commit %s does not match the fetched ref %s.\n' "$revision" "$ref" >&2
    exit 1
fi

# Check the runtime before touching the active checkout.
for tool in node tesseract .venv/bin/python node_modules/.bin/vultc; do
    command -v "$tool" >/dev/null || { printf 'Missing %s.\n' "$tool" >&2; exit 1; }
done
tesseract --list-langs | grep -Fx eng >/dev/null || { printf 'Install Tesseract English data.\n' >&2; exit 1; }
git show "$revision:package-lock.json" | node -e '
    const lock = JSON.parse(require("fs").readFileSync(0, "utf8"));
    const expected = lock.packages["node_modules/vult"].version;
    if (parseInt(process.versions.node) < 22 || require("./node_modules/vult/package.json").version !== expected)
        throw new Error("Use Node.js 22 or later and Vult " + expected);
'
# Read the helper and manifest from the reviewed target, not the old checkout.
# Fail before changing HEAD or restarting; do not mutate the live environment.
git show "$revision:scripts/check_vps_requirements.py" | .venv/bin/python - "$revision"
.venv/bin/python -m pip check
.venv/bin/python -c 'import cv2, numpy, pdfplumber; from defusedxml import ElementTree'
if [[ $mode == --dry-run ]]; then
    printf 'Preflight passed for %s. Current revision is %s. No restart requested.\n' "$revision" "$previous_revision"
    exit 0
fi

restart_attempted=0
rollback() {
    local exit_code=$?
    trap - EXIT HUP INT TERM
    if (( exit_code != 0 )) && [[ $(git rev-parse HEAD) == "$revision" ]]; then
        printf 'Deployment failed. Restoring %s.\n' "$previous_revision" >&2
        if [[ -n $previous_branch && $(git rev-parse "refs/heads/$previous_branch") == "$previous_revision" ]]; then
            git switch --no-overwrite-ignore "$previous_branch" || exit "$exit_code"
        else
            git switch --no-overwrite-ignore --detach "$previous_revision" || exit "$exit_code"
        fi
        if (( restart_attempted )); then
            sudo systemctl restart "$service" || printf 'Could not restart the restored service.\n' >&2
        fi
    fi
    exit "$exit_code"
}

if [[ $revision != "$previous_revision" ]]; then
    sudo -v
    trap rollback EXIT
    trap 'exit 130' HUP INT TERM
    git switch --no-overwrite-ignore --detach "$revision"
    .venv/bin/python -m circuit2dsp.spice_runtime --prepare
    .venv/bin/python scripts/prepare_reference.py
    restart_attempted=1
    sudo systemctl restart "$service"
else
    printf 'Already at %s. Checking the service without a restart.\n' "$revision"
fi

.venv/bin/python - <<'PY'
from hashlib import sha256
import json
from pathlib import Path
from time import sleep
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

base = "http://127.0.0.1:3010/circuit2vult"
for attempt in range(20):
    try:
        with urlopen(base + "/studio/circuits", timeout=2) as response:
            json.load(response)
        break
    except (URLError, TimeoutError):
        if attempt == 19:
            raise
        sleep(1)

# Check the exact frontend revision, legacy mount and active DSP compiler.
for route, asset in (("/", "web/circuit-studio.html"), ("/library.js", "web/library.js"),
                     ("/live.js", "web/live.js"), ("/live-kernels.js", "web/live-kernels.js"),
                     ("/music.js", "web/music.js"),
                     ("/drawing-editor.js", "web/drawing-editor.js"),
                     ("/music-worklet.js", "web/music-worklet.js"),
                     ("/performance.js", "web/performance.js"),
                     ("/dsp-core.js", "web/dsp-core.js"), ("/audit.js", "web/audit.js"), ("/inspection.js", "web/inspection.js"), ("/ac-review.js", "web/ac-review.js"), ("/comparison.js", "web/comparison.js"), ("/compressor-wav.js", "web/compressor-wav.js"), ("/drive-wav-client.js", "web/drive-wav-client.js"), ("/drive-wav-worker.js", "web/drive-wav-worker.js"), ("/schmitt-keys.js", "web/schmitt-keys.js"), ("/studio.css", "web/studio.css"),
                     ("/instruments.js", "web/instruments.js"), ("/references/poc-00", "web/monotron.html")):
    with urlopen(base + route, timeout=10) as response:
        if response.read() != Path(asset).read_bytes():
            raise SystemExit("Unexpected deployed file: " + asset)

probe = Request(base + "/analyze",
                data=b"VR1 in a 22k\nC1 a 0 10n\nR2 a out 10k\nC3 out 0 47n\nRLOAD out 0 22k\n",
                headers={"Content-Type": "text/plain", "X-Resistance-Fraction": "0.5"})
with urlopen(probe, timeout=45) as response:
    model = json.load(response)
    if model.get("control") != "VR1" or "filter_sample(x, 0.5)" not in model["source"] or not model.get("kernel"):
        raise SystemExit("The adjustable ladder did not compile at 50%.")

fixtures = Path("fixtures/raster")
annotation = json.loads((fixtures / "high_pass_scan_review.json").read_text())

def post(endpoint, pdf, data):
    request = Request(
        base + "/" + endpoint,
        data=pdf,
        headers={
            "Content-Type": "application/pdf",
            "Accept": "application/json",
            "X-Raster-Review": quote(json.dumps(data, separators=(",", ":"))),
        },
    )
    with urlopen(request, timeout=90) as response:
        return json.load(response)

for name in ("high_pass_scan", "high_pass_open_scan"):
    pdf = (fixtures / f"{name}.pdf").read_bytes()
    annotation["pdf_sha256"] = sha256(pdf).hexdigest()
    proposal = post("raster-proposal", pdf, annotation)
    draft = proposal.get("draft_review")
    if name == "high_pass_open_scan":
        if draft is not None:
            raise SystemExit("The open-wire control produced an export draft.")
        continue
    if draft is None:
        raise SystemExit("The intact scan did not produce an OCR draft.")
    result = post("raster-export", pdf, {**draft, "confirmed": True})
    if set(result["netlist"].splitlines()) != {"C1 in out 100n", "R1 out 0 10k"}:
        raise SystemExit("The reviewed export returned an unexpected netlist.")
    if not result["source"].strip():
        raise SystemExit("The reviewed export did not return Vult code.")
PY

.venv/bin/python scripts/check_deployment.py
trap - EXIT HUP INT TERM
printf 'Deployed %s. Previous revision: %s.\n' "$revision" "$previous_revision"

if [[ $mode == --public ]]; then
    # A proxy or cache error should never roll back a healthy origin.
    .venv/bin/python scripts/check_deployment.py --public
    .venv/bin/python scripts/check_public.py
fi

# Hosting

[Circuit2DSP](../README.md) · [Documentation](README.md)

The Studio page can run from a static host for the built-in examples and text netlists. Full PDF recognition, local OCR, confirmed scan review and Vult generation use the Python service. To publish the complete workflow, run that service on an application host and serve both the UI and API from the same origin. A Cloudflare Tunnel can route a public hostname to that service. GitHub Pages can host the static examples.

## Update an existing VPS

Run as the service checkout owner on the configured Linux VPS. The checkout must be clean. Use a reviewed full commit ID and the exact branch or tag that points to it. This works from an older checkout. The first pass fetches the ref, verifies the revision, locks the checkout for preflight and checks Node 22+, Vult, the target revision’s pinned Python requirements (including nested requirements files), installed dependency compatibility, runtime imports and English Tesseract. It does not switch files or restart the service.

```bash
(
  set -euo pipefail
  rev=REVIEWED_40_CHARACTER_COMMIT
  ref=refs/heads/main
  mode=--dry-run
  root=$(systemctl show circuit2vult.service -p WorkingDirectory --value)
  test -n "$root" && cd "$root" || exit 1
  git fetch --no-tags -- origin "$ref"
  test "$(git rev-parse 'FETCH_HEAD^{commit}')" = "$rev"
  script=$(git show "$rev:scripts/deploy-vps.sh")
  bash -c "$script" deploy-vps "$rev" "$ref" "$mode"
)
```

Set `mode=--public` to apply the same pinned update and run public checks. A checkout already at that commit is checked without restarting. A failed local check after switching restores the previous revision and restarts it if a restart was attempted. A failed proxy check leaves the healthy origin running. Inspect the loopback service and proxy before retrying. The update reuses installed dependencies; it does not install packages or change the virtual environment automatically. If preflight reports a missing or incompatible Python package, install the reported pin in the service checkout’s `.venv` (for example `.venv/bin/python -m pip install defusedxml==0.7.1` for the 0.10.1 XML parser), then repeat the dry-run. Do not force the deployment or downgrade the active environment blindly. Keep WDF compilation, benchmarks and optional comparison readers on the development machine.

## Deploy under the freeforge domain

Serve Circuit2DSP at `/circuit2vult/`. The application recognizes this prefix for the Studio, Workbench, examples and all upload endpoints. Use a checkout of the tested revision on the Oracle VM, with Node.js and Tesseract installed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-review.txt
npm ci --omit=dev
.venv/bin/python app.py --port 3010
```

On the Oracle Linux 9 x86-64 deployment, Python 3.12 and Git came from BaseOS and AppStream, Node.js from the `nodejs:22/common` module, and Tesseract with `tesseract-langpack-eng` from Oracle Developer EPEL. Check `tesseract --list-langs` for `eng` and install the pinned dependencies in the virtual environment. The 1 GiB VM ran out of memory during package installation. A 2 GiB swap file and separate package transactions allowed setup to finish.

For an application-only update, run [the deploy script](../scripts/deploy-vps.sh) as the account that owns the service checkout and can restart `circuit2vult.service` through sudo. Pass the full commit SHA and its Git ref. The script reads the checkout path from the unit, requires the commit to equal the fetched ref, restarts the service and checks the loopback Studio API. It compares deployed assets byte for byte, compiles the switched RC ladder at 50%, exports an intact RC scan and checks that an open-wire scan withholds an OCR draft. If the update fails, it restores the previous checkout and restarts the service. The installed Python, Node and Tesseract dependencies are required. The script also checks the Monotron pin audit and a synthetic AC export through the legacy mount.

```sh
bash scripts/deploy-vps.sh "$revision" "$ref"
```

Run the application server (`app.py --port 3010`) under a separate systemd service using a dedicated unprivileged account and the checkout as its working directory. Keep the listener on loopback. In Cloudflare Tunnel, add a tunnel origin hostname pointing to `http://127.0.0.1:3010`. Restrict the origin hostname to the Worker using Cloudflare Access and a service token, supplied to the Worker as secrets.

In the existing freeforge Worker, forward just `/circuit2vult` and `/circuit2vult/*` before the asset fallback. Add both patterns to `assets.run_worker_first`, retaining `/oracle-health`. Redirect `/circuit2vult` to `/circuit2vult/` on the public host. For requests under `/circuit2vult/`, forward the original method, body, query and path to the fixed tunnel origin. Set the two Access headers from Worker secrets and use manual redirect handling. Forward `X-Resistance-Fraction` on both `/convert` and `/analyze`. [Check the exported setting](controls.md#check-an-exported-setting) on the public host.

Verify the existing freeforge homepage and health response alongside a vector upload and raster OCR review at the public path. The same path can be tested locally with `CIRCUIT_PREFIX=1 python scripts/check_studio.py`.

## Check a public deployment

Run `python3 scripts/check_public.py` with curl installed. The [Studio monitor](../.github/workflows/studio.yml) runs this check on a 15-minute schedule and supports manual runs. It loads both public pages and submits a synthetic ladder to each host. It checks for a 50% Vult default on `/convert` and a compiled model with a 75% default on `/analyze`. A second failure after a retry fails the run.

If the public check fails, compare with the loopback checks below. If only public settings fail, check that the Worker forwards `X-Resistance-Fraction`. Scheduled checks can be delayed and cannot detect every outage.

## Runtime dependencies

Use the service checkout's `.venv` with Python 3.12 and the review dependencies. The application update prepares the [verified Korg reference](../scripts/prepare_reference.py) and its inspection crop. It reuses a matching local PDF. Neither file ships in the release.

The AC validator prefers the system `libngspice.so.0`. If unavailable on Linux x86-64, the deploy script runs [the setup helper](../circuit2dsp/spice_runtime.py) with `--prepare`. It retrieves one pinned [conda-forge archive](https://conda.anaconda.org/conda-forge/linux-64/ngspice-lib-38-h7017330_0.tar.bz2) over HTTPS. It checks SHA-256 on the archive and the shared object, loads the library to check dependencies and stores it under `.venv/lib/circuit2dsp/`. The host must provide compatible runtime libraries including libgomp, libstdc++, readline 8 and libtinfo 6. A failed download or dependency check aborts deployment. Normal requests never download native code.

The application restart interrupts active requests briefly. Failed loopback checks restore the previous Git revision and restart the service. Verified files under `.venv` and the ignored reference files remain cached. Use the [public verification procedure](#verify-050-without-restarting) on a 0.5.0 checkout. It sends only a generated divider image, its review and a synthetic RC ladder. Public network failures do not trigger a rollback.

## Deploy 0.8.0

Run this in Bash as the service checkout owner. The command verifies the tagged commit before loading its deployment script. Keep the existing virtual environment and Node dependencies. See [runtime dependencies](#runtime-dependencies) for the Korg reference and ngspice setup.

```bash
(
  set -euo pipefail
  cd "$(systemctl show circuit2vult.service -p WorkingDirectory --value)"
  ref=refs/tags/v0.8.0
  rev=852a95fe0d449262339adf581a037be17f9c1463
  git fetch --no-tags origin "$ref"
  test "$(git rev-parse 'FETCH_HEAD^{commit}')" = "$rev"
  script=$(mktemp)
  trap 'rm -f "$script"' EXIT
  git show "$rev:scripts/deploy-vps.sh" > "$script"
  bash "$script" "$rev" "$ref"
  .venv/bin/python scripts/check_deployment.py --public
  .venv/bin/python scripts/check_public.py
)
```

The update checks the worklet, performance engine, music controls, schematic editor, the Korg reference and the 0.5 V AC divider locally. After the service restarts, it checks both public paths using the deployment checker identifier. The final probes exercise conversion and compilation with two potentiometer settings. A public check failure after the `Deployed` message leaves the new revision active.

## Verify 0.8.0 without restarting

Run these checks from the service directory to retry after a public route or cache problem. The editor and music assets must match their tagged files. The optional plugin build tools stay on your music workstation.

```bash
(
  set -euo pipefail
  cd "$(systemctl show circuit2vult.service -p WorkingDirectory --value)"
  .venv/bin/python scripts/check_deployment.py
  .venv/bin/python scripts/check_deployment.py --public
  .venv/bin/python scripts/check_public.py
)
```

For the previous procedure, see [Deploy 0.7.0](https://github.com/mdmarinato/circuit2dsp/blob/v0.8.0/docs/deployment.md#deploy-070).

## Deploy 0.6.0

Run this in Bash as the service checkout owner. The command verifies the tagged commit before loading its deployment script. Keep the existing virtual environment and Node dependencies. See [runtime dependencies](#runtime-dependencies) for the Korg reference and ngspice setup.

```bash
(
  set -euo pipefail
  cd "$(systemctl show circuit2vult.service -p WorkingDirectory --value)"
  ref=refs/tags/v0.6.0
  rev=49c2077f736296445a50cb3038086a6deb09605f
  git fetch --no-tags origin "$ref"
  test "$(git rev-parse 'FETCH_HEAD^{commit}')" = "$rev"
  script=$(mktemp)
  trap 'rm -f "$script"' EXIT
  git show "$rev:scripts/deploy-vps.sh" > "$script"
  bash "$script" "$rev" "$ref"
  .venv/bin/python scripts/check_deployment.py --public
  .venv/bin/python scripts/check_public.py
)
```

The update checks the music panel script, the Korg reference and the 0.5 V AC divider locally. After the service restarts, it checks both public paths using the deployment checker identifier. The final probes exercise conversion and compilation with two potentiometer settings. A public check failure after the `Deployed` message leaves the new revision active.

## Verify 0.6.0 without restarting

Run these checks from the service directory to retry after a public route or cache problem. The music script must match the tagged file. The optional plugin build tools stay on your music workstation.

```bash
(
  set -euo pipefail
  cd "$(systemctl show circuit2vult.service -p WorkingDirectory --value)"
  .venv/bin/python scripts/check_deployment.py
  .venv/bin/python scripts/check_deployment.py --public
  .venv/bin/python scripts/check_public.py
)
```

## Deploy 0.5.0

Run this in Bash as the service checkout owner. The command verifies the tagged commit before loading its deployment script. Keep the existing virtual environment and Node dependencies. See [runtime dependencies](#runtime-dependencies) for the Korg reference and ngspice setup.

```bash
(
  set -euo pipefail
  cd "$(systemctl show circuit2vult.service -p WorkingDirectory --value)"
  ref=refs/tags/v0.5.0
  rev=8ba495bb82b29b9b2b4e5b3396a8c404b9617eaf
  git fetch --no-tags origin "$ref"
  test "$(git rev-parse 'FETCH_HEAD^{commit}')" = "$rev"
  script=$(mktemp)
  trap 'rm -f "$script"' EXIT
  git show "$rev:scripts/deploy-vps.sh" > "$script"
  bash "$script" "$rev" "$ref"
)
```

A successful update prints the deployed and previous commits after all local checks pass. Continue with the public checks below.

## Verify 0.5.0 without restarting

Run this block separately after an update or to recheck an existing deployment. It leaves the checkout and the running service unchanged. The original 0.5.0 checker uses Python's default HTTP client identifier, which received HTTP 403 with Cloudflare error 1010 on both hosts. The block identifies the checker explicitly for that Python process. The [current checker](../scripts/check_deployment.py) sends this identifier directly with `--public`.

```bash
(
  set -euo pipefail
  cd "$(systemctl show circuit2vult.service -p WorkingDirectory --value)"
  .venv/bin/python scripts/check_deployment.py
  .venv/bin/python - <<'PY'
from urllib.request import build_opener, install_opener
from scripts.check_deployment import HOSTS, check

client = build_opener()
client.addheaders = [("User-Agent", "Circuit2DSP-Deployment-Check/1.0 (+https://github.com/mdmarinato/circuit2dsp)")]
install_opener(client)
for host in HOSTS:
    check(host)
PY
  .venv/bin/python scripts/check_public.py
)
```

If loopback passes but an external request fails, check the reported URL and HTTP status. A public error after the `Deployed` message leaves the new revision running.

## Deployment history

The live Circuit2DSP Studio runs on the Oracle VPS behind a Cloudflare Tunnel. The Freeforge Worker routes Studio and API requests to the tunnel. The current public address and the legacy Freeforge path both responded after deployment. [Live Studio](https://circuit2dsp.mdmarinato.dpdns.org/) · [Freeforge Worker](https://github.com/mdmarinato/freeforge) · [Legacy address](https://freeforge.mdmarinato.workers.dev/circuit2vult/)

On December 22, 2026, both public routes served Studio [0.9.0](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.9.0), and their `/studio/circuits` endpoints returned valid JSON. This public check does not cover local service logs, audio latency, or physical circuit measurements.

On December 15, 2026, the VPS moved from `2bd37e1` to [0.5.0](https://github.com/mdmarinato/circuit2dsp/tree/v0.5.0) at `8ba495b`. Loopback passed. Both public hosts returned Studio 0.5.0, the Monotron pin audit and crop, and a 0.5 V AC divider export with the identified checker. The adjustable RC ladder passed at 50% and 75% on both hosts.

On December 15, 2026, [Freeforge #23](https://github.com/mdmarinato/freeforge/pull/23) restored potentiometer settings on both public hosts. The 50% and 75% checks passed on Studio 0.4.0. The VPS required no changes.

Earlier that day, the public Studio assets matched [v0.3.2](https://github.com/mdmarinato/circuit2dsp/tree/v0.3.2). Public exports returned the full resistance at both 50% and 75%. If the [public check](#check-a-public-deployment) fails, use the [local service](install.md#run-locally) for adjustable exports.

On December 14, 2026, the VPS moved from `ee3a549` to `bf77678`. The public Studio assets matched the revision and a two-run JSON export passed.

On December 9, 2026, production moved from `ae0e178` to `92333d8` from `codex/circuit2dsp-foundation`. The VPS runs `circuit2vult.service` on loopback port 3010. After deployment, the public API returned the reference module list, recognized and exported the intact high-pass RC scan as Vult, and withheld the draft for the open-wire scan. Use the [deployment procedure](#deploy-under-the-freeforge-domain) for future application updates and repeat those public checks. [Deployed commit](https://github.com/mdmarinato/circuit2dsp/commit/92333d8fa1d8185799a5e031b3ef15a95daaf6db) · [Revision checks](https://github.com/mdmarinato/circuit2dsp/actions/runs/48396116176)

The origin hostname also accepts public requests. Routing it exclusively through the Worker requires an Access policy and service credentials.

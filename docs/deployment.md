# Hosting

[Circuit2DSP](../README.md) · [Documentation](README.md)

The Studio page can run from a static host for the built-in examples and text netlists. Full PDF recognition, local OCR, confirmed scan review and Vult generation use the Python service. To publish the complete workflow, run that service on an application host and serve both the UI and API from the same origin. A Cloudflare Tunnel can route a public hostname to that service. GitHub Pages can host the static examples.

## Deploy under the freeforge domain

Serve Circuit2DSP at `/circuit2vult/`. The application recognizes this prefix for the Studio, Workbench, examples and all upload endpoints. Use a checkout of the tested revision on the Oracle VM, with Node.js and Tesseract installed.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-review.txt
npm ci --omit=dev
.venv/bin/python app.py --port 3010
```

On the Oracle Linux 9 x86-64 deployment, Python 3.12 and Git came from BaseOS and AppStream, Node.js from the `nodejs:22/common` module, and Tesseract with `tesseract-langpack-eng` from Oracle Developer EPEL. Check `tesseract --list-langs` for `eng` and install the pinned dependencies in the virtual environment. The 1 GiB VM ran out of memory during package installation. A 2 GiB swap file and separate package transactions allowed setup to finish.

For an application-only update, run [the deploy script](../scripts/deploy-vps.sh) as the account that owns the service checkout and can restart `circuit2vult.service` through sudo. Pass the full commit SHA and its Git ref. The script reads the checkout path from the unit, requires the commit to equal the fetched ref, restarts the service and checks the loopback Studio API. It compares deployed assets byte for byte, compiles the switched RC ladder at 50%, exports an intact RC scan and checks that an open-wire scan withholds an OCR draft. If the update fails, it restores the previous checkout and restarts the service. The installed Python, Node and Tesseract dependencies are required.

```sh
bash scripts/deploy-vps.sh "$revision" "$ref"
```

Run the application server (`app.py --port 3010`) under a separate systemd service using a dedicated unprivileged account and the checkout as its working directory. Keep the listener on loopback. In Cloudflare Tunnel, add a tunnel origin hostname pointing to `http://127.0.0.1:3010`. Restrict the origin hostname to the Worker using Cloudflare Access and a service token, supplied to the Worker as secrets.

In the existing freeforge Worker, forward just `/circuit2vult` and `/circuit2vult/*` before the asset fallback. Add both patterns to `assets.run_worker_first`, retaining `/oracle-health`. Redirect `/circuit2vult` to `/circuit2vult/` on the public host. For requests under `/circuit2vult/`, forward the original method, body, query and path to the fixed tunnel origin. Set the two Access headers from Worker secrets and use manual redirect handling. Forward `X-Resistance-Fraction` on both `/convert` and `/analyze`. [Check the exported setting](controls.md#check-an-exported-setting) on the public host.

Verify the existing freeforge homepage and health response alongside a vector upload and raster OCR review at the public path. The same path can be tested locally with `CIRCUIT_PREFIX=1 python scripts/check_studio.py`.

## Check a public deployment

Run `python3 scripts/check_public.py` with curl installed. The [Studio monitor](../.github/workflows/studio.yml) runs this check on a 15-minute schedule and supports manual runs. It loads both public pages and submits a synthetic ladder to each host. It checks for a 50% Vult default on `/convert` and a compiled model with a 75% default on `/analyze`. A second failure after a retry fails the run.

If the public check fails, compare with the loopback checks below. If only public settings fail, check that the Worker forwards `X-Resistance-Fraction`. Scheduled checks can be delayed and cannot detect every outage.

## Deploy 0.4.1

Run this in Bash as the service checkout owner. It checks the release commit before loading its deployment script. The dependency versions are unchanged from 0.3.2.

```bash
(
  set -eu
  cd "$(systemctl show circuit2vult.service -p WorkingDirectory --value)"
  ref=refs/tags/v0.4.1
  rev=c8f11e693af619f31833c4b5883c4a7f55dcc5cb
  git fetch --no-tags origin "$ref"
  test "$(git rev-parse 'FETCH_HEAD^{commit}')" = "$rev"
  script=$(mktemp)
  trap 'rm -f "$script"' EXIT
  git show "$rev:scripts/deploy-vps.sh" > "$script"
  bash "$script" "$rev" "$ref"
)
```

After the local checks pass, confirm the public Studio title shows 0.4.1 and run `python3 scripts/check_public.py` to test both hosts. The deployment script checks loopback only.

## Deployment history

The live Circuit2DSP Studio runs on the Oracle VPS behind a Cloudflare Tunnel. The Freeforge Worker routes Studio and API requests to the tunnel. The current public address and the legacy Freeforge path both responded after deployment. [Live Studio](https://circuit2dsp.mdmarinato.dpdns.org/) · [Freeforge Worker](https://github.com/mdmarinato/freeforge) · [Legacy address](https://freeforge.mdmarinato.workers.dev/circuit2vult/)

On December 15, 2026, [Freeforge #23](https://github.com/mdmarinato/freeforge/pull/23) restored potentiometer settings on both public hosts. The 50% and 75% checks passed on Studio 0.4.0. The VPS required no changes.

Earlier that day, the public Studio assets matched [v0.3.2](https://github.com/mdmarinato/circuit2dsp/releases/tag/v0.3.2). Public exports returned the full resistance at both 50% and 75%. If the [public check](#check-a-public-deployment) fails, use the [local service](install.md#run-locally) for adjustable exports.

On December 14, 2026, the VPS moved from `ee3a549` to `bf77678`. The public Studio assets matched the revision and a two-run JSON export passed.

On December 9, 2026, production moved from `ae0e178` to `92333d8` from `codex/circuit2dsp-foundation`. The VPS runs `circuit2vult.service` on loopback port 3010. After deployment, the public API returned the reference module list, recognized and exported the intact high-pass RC scan as Vult, and withheld the draft for the open-wire scan. Use the [deployment procedure](#deploy-under-the-freeforge-domain) for future application updates and repeat those public checks. [Deployed commit](https://github.com/mdmarinato/circuit2dsp/commit/92333d8fa1d8185799a5e031b3ef15a95daaf6db) · [Revision checks](https://github.com/mdmarinato/circuit2dsp/actions/runs/48396116176)

The origin hostname also accepts public requests. Routing it exclusively through the Worker requires an Access policy and service credentials.

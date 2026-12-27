"""Bundle the committed POC-01 for private, offline file:// testing."""
import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

PAGE = "web/references/poc-01.html"
STYLE = "web/references/poc-01.css"
SCRIPTS = ("web/live-kernels.js", "web/dsp-core.js", "web/references/poc-01.js")
OUTPUT = "poc-01-local-preview.html"


def substitute(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one POC-01 template marker: {old!r}")
    return text.replace(old, new, 1)


def embed(assets):
    def wrapped(path, element):
        raw = assets[path]
        # HTML source normalization would change the embedded bytes or CSP hash.
        raw.decode("utf-8")
        if b"\r" in raw or b"\0" in raw or re.search(
                rb"</" + element + rb"(?:[>/\s]|$)", raw, re.IGNORECASE):
            raise ValueError(f"Asset is unsafe to inline intact: {path}")
        return b"\n" + raw + (b"\n" if not raw.endswith(b"\n") else b"")

    def csp(data):
        return b"'sha256-" + b64encode(sha256(data).digest()) + b"'"

    css = wrapped(STYLE, b"style")
    scripts = [wrapped(path, b"script") for path in SCRIPTS]
    page = assets[PAGE]
    page = substitute(page, b"<head>", b"<head>\n" +
        b'<meta http-equiv="Content-Security-Policy" content="' +
        b"default-src 'none'; base-uri 'none'; form-action 'none'; connect-src 'none'; " +
        b"style-src " + csp(css) + b"; script-src " + b" ".join(map(csp, scripts)) + b'">')
    page = substitute(page, b'<link rel="stylesheet" href="poc-01.css">',
                      b"<style>" + css + b"</style>")
    for path in ("../live-kernels.js", "../dsp-core.js", "poc-01.js"):
        page = substitute(page, f'<script defer src="{path}"></script>\n'.encode(), b"")
    page = substitute(page, '<a id="studio-link" href="../">← Circuit2DSP Studio</a>'.encode(),
                      b'<span id="studio-link">Local preview; not a release</span>')
    # Unlike external scripts with defer, inline scripts execute immediately.
    return substitute(page, b"</body>", b"".join(
        b"<script>" + script + b"</script>\n" for script in scripts) + b"</body>")


def package(source, dest):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(source), *args])

    commit = git("rev-parse", "HEAD").decode().strip()
    tree = git("rev-parse", f"{commit}^{{tree}}").decode().strip()
    assets = {path: git("show", f"{commit}:{path}") for path in (PAGE, STYLE, *SCRIPTS)}
    page = embed(assets)
    report = {
        "kind": "private_local_preview_not_a_release",
        "commit": commit,
        "tree": tree,
        "inputs_sha256": {path: sha256(data).hexdigest() for path, data in assets.items()},
        "output": {"name": OUTPUT, "sha256": sha256(page).hexdigest()},
    }
    # Complete both writes before reserving the destination. A failed write
    # must not leave an apparent bundle without its provenance.
    with TemporaryDirectory(prefix=".poc01-", dir=dest.parent) as directory:
        stage = Path(directory)
        (stage / OUTPUT).write_bytes(page)
        (stage / "provenance.json").write_text(json.dumps(report, indent=2) + "\n",
                                               encoding="utf-8", newline="\n")
        dest.mkdir(exist_ok=False)
        installed = []
        try:
            # Move the manifest first; the HTML appears only when both exist.
            for name in ("provenance.json", OUTPUT):
                target = dest / name
                (stage / name).rename(target)
                installed.append(target)
        except OSError:
            for path in installed:
                path.unlink()
            dest.rmdir()
            raise
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new directory; existing files will not be overwritten")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1],
                        help="checkout at the exact trusted POC-01 commit")
    args = parser.parse_args()
    try:
        print(json.dumps(package(args.source, args.destination), indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

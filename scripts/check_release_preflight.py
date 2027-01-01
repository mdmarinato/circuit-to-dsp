"""Read-only GitHub release guard: skip only an exact existing publication."""

import argparse
from hashlib import file_digest
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    """Never forward a CI credential to a redirect destination."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def github_reader(token):
    opener = build_opener(NoRedirect())
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Circuit2DSP-release-preflight",
    }
    if token:
        headers["Authorization"] = "Bearer " + token

    def read(path, *, allow_missing=False):
        try:
            with opener.open(Request("https://api.github.com/" + path, headers=headers), timeout=40) as page:
                raw = page.read(1_048_577)
        except HTTPError as error:
            with error:
                if error.code == 404 and allow_missing:
                    return None
                raise ValueError(f"GitHub release lookup returned HTTP {error.code}.") from error
        except (URLError, TimeoutError) as error:
            raise ValueError("Could not verify existing GitHub release state.") from error
        if len(raw) > 1_048_576:
            raise ValueError("GitHub metadata exceeded the preflight limit.")
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("Invalid GitHub metadata.")
        return parsed

    return read


def local_digests(tag, directory):
    version = tag.removeprefix("v")
    names = {f"circuit2dsp-{version}.{ext}" for ext in ("tar.gz", "zip")}
    names |= {"poc-00.html", "SHA256SUMS.txt"}
    if {p.name for p in directory.iterdir()} != names:
        raise ValueError("Local package must contain exactly the four release files.")
    digests = {}
    for name in sorted(names):
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Use ordinary local release files.")
        with path.open("rb") as stream:
            digests[name] = ("sha256:" + file_digest(stream, "sha256").hexdigest(), os.fstat(stream.fileno()).st_size)
    return digests


def preflight(repository, tag, commit, directory, read):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Expected a GitHub owner/repository.")
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[1-9][0-9]*)?", tag):
        raise ValueError("Expected a stable or RC version tag.")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Expected the exact checked-out Git commit.")
    expected = local_digests(tag, directory)
    repo = "repos/" + repository
    # A merge can exceed the metadata cap through its file patches alone.
    # The resolved commit SHA is present on every page, including for annotated tags.
    current = read(f"{repo}/commits/{quote('tags/' + tag, safe='')}?per_page=1")
    if current.get("sha") != commit:
        raise ValueError("The remote release tag does not point at this exact source.")
    release = read(f"{repo}/releases/tags/{tag}", allow_missing=True)
    if release is None:
        return "absent"
    if (release.get("tag_name") != tag or release.get("draft") is not False
            or release.get("prerelease") is not ("-rc." in tag)):
        raise ValueError("An existing release has a conflicting publication status.")
    assets = release.get("assets")
    if not isinstance(assets, list) or len(assets) != len(expected):
        raise ValueError("An existing release has a conflicting asset set.")
    observed = {}
    for asset in assets:
        if (not isinstance(asset, dict) or asset.get("state") != "uploaded"
                or not isinstance(asset.get("name"), str) or asset["name"] in observed):
            raise ValueError("An existing release has an invalid or duplicate asset.")
        observed[asset["name"]] = (asset.get("digest"), asset.get("size"))
    if observed != expected:
        raise ValueError("An existing release does not match the verified asset digests and sizes.")
    return "identical"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    parser.add_argument("tag")
    parser.add_argument("commit")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        print(preflight(args.repository, args.tag, args.commit, args.directory,
                        github_reader(os.environ.get("GH_TOKEN"))))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Release preflight refused: {error}\n")


if __name__ == "__main__":
    main()

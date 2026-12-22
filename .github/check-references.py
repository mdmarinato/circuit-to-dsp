"""Check local inline Markdown links and heading anchors."""

from functools import cache
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit


root = Path(__file__).resolve().parents[1]
tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
files = [root / name for name in tracked.decode().split("\0") if name]
links = re.compile(r"\]\(<?([^\s)>]*)")
repo_urls = (
    "https://github.com/mdmarinato/circuit-to-dsp/blob/main/",
    "https://github.com/mdmarinato/circuit2dsp/blob/main/",
)
errors = []


def markdown_prose(path):
    return re.sub(r"(?ms)^ *```[^\n]*\n.*?^ *```[^\n]*", "", path.read_text())


@cache
def heading_anchors(path):
    anchors = set()
    for heading in re.findall(r"(?m)^#{1,6}\s+(.+)$", markdown_prose(path)):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        anchor = slug
        suffix = 0
        while anchor in anchors:
            suffix += 1
            anchor = f"{slug}-{suffix}"
        anchors.add(anchor)
    return anchors


for source in sorted(path for path in files if path.suffix == ".md" and path.is_file()):
    prose = markdown_prose(source)
    for link in links.findall(prose):
        if not link:
            errors.append(f"{source.relative_to(root)}: empty link")
            continue
        # GitHub renders release notes outside the repository, so guide URLs are absolute.
        repo_url = next((prefix for prefix in repo_urls if link.startswith(prefix)), None)
        target = urlsplit("/" + link[len(repo_url):] if repo_url else link)
        if target.scheme or target.netloc:
            continue
        path = unquote(target.path)
        destination = source.parent / path if path else source
        if path.startswith("/"):
            destination = root / path.lstrip("/")
        destination = destination.resolve()
        if not destination.is_relative_to(root) or not destination.exists() or (
            target.fragment and destination.suffix.lower() == ".md"
            and unquote(target.fragment) not in heading_anchors(destination)
        ):
            errors.append(f"{source.relative_to(root)}: {link}")

if errors:
    raise SystemExit("Missing local references:\n" + "\n".join(errors))
print("Local Markdown links verified.")

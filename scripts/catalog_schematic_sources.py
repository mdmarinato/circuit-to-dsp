"""Index public schematic-source links without downloading source assets."""
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError
from urllib.parse import unquote, urldefrag, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser
import time

ROOT = Path(__file__).resolve().parents[1]
AGENT = "Circuit2DSPIndex/1.0"
SECONDARY_INDEX = {"catgirl-synth": "https://www.elby-designs.com/webtek/cgs/cgs.htm"}
MEDIA_ORIGINS = {"catgirl-synth": {"static.wikitide.net", "static.miraheze.org"},
                 "eddy-bergman": {"blogger.googleusercontent.com", "1.bp.blogspot.com"}}
ASSET_TYPES = {
    ".pdf": "pdf", ".png": "image", ".jpg": "image", ".jpeg": "image",
    ".gif": "image", ".svg": "image", ".kicad_sch": "kicad_schematic",
    ".kicad_pcb": "pcb_layout", ".kicad_pro": "cad_project",
    ".dch": "diptrace_schematic", ".dip": "pcb_layout", ".sch": "legacy_schematic",
    ".schdoc": "altium_schematic", ".xml": "xml_evidence",
    ".cir": "text_netlist", ".net": "text_netlist", ".sp": "text_netlist",
    ".spice": "text_netlist", ".ctz": "circuitjs",
    ".zip": "archive", ".7z": "archive", ".csv": "component_data",
    ".xlsx": "component_data", ".jed": "programmable_logic_data",
}
FORBIDDEN = {"login", "signin", "wp-admin", "special:", "user:", "talk:", "category:"}


def kind(url):
    path = urlsplit(url).path if "://" in url else url
    return ASSET_TYPES.get(PurePosixPath(unquote(path)).suffix.lower())


def host(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def safe_in_scope(url, allowed_host):
    u = urlsplit(url)
    return (
        u.scheme == "https" and host(url) == allowed_host
        and not (u.username or u.password or u.port)
    )


class ScopeRedirect(HTTPRedirectHandler):
    def __init__(self, allowed_host):
        super().__init__()
        self.allowed_host = allowed_host

    def redirect_request(self, req, fp, status, msg, headers, newurl):
        if not safe_in_scope(newurl, self.allowed_host):
            raise ValueError("Redirect left the allowed public origin.")
        return super().redirect_request(req, fp, status, msg, headers, newurl)


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items = []
        self.anchor = None

    def handle_starttag(self, tag, attributes):
        props = dict(attributes)
        if tag == "a" and props.get("href"):
            self.anchor = [props["href"], []]
        if tag == "img" and props.get("src"):
            self.items.append((props["src"], props.get("alt") or ""))

    def handle_data(self, data):
        if self.anchor:
            self.anchor[1].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor:
            self.items.append((self.anchor[0], " ".join(" ".join(self.anchor[1]).split())))
            self.anchor = None


def page_allowed(source_id, url):
    u = urlsplit(url)
    path = unquote(u.path).lower()
    if any(bit in path for bit in FORBIDDEN) or kind(url):
        return False
    if u.query and source_id not in {"mfos-alien-screamer", "eddy-bergman"}:
        return False
    if source_id == "catgirl-synth":
        if host(url) == "elby-designs.com":
            return path.startswith("/webtek/cgs/") and path.endswith(("/", ".htm", ".html"))
        leaf = path.removeprefix("/wiki/")
        return path.startswith("/wiki/") and (leaf.startswith(("cgs", "catgirl", "ken_stone")) or leaf.startswith("file:cgs"))
    if source_id == "mfos-alien-screamer":
        return "alienscreamer" in (path+u.query.lower())
    if source_id == "thomas-henry-vco-1":
        return path.startswith("/thomas_henry/") and "vco-1" in path
    if source_id == "eddy-bergman":
        return path.endswith(".html") or path == "/" or (path.startswith("/search") and "updated-max=" in u.query)
    return path.endswith(("/", ".html", ".htm", ".php")) or not PurePosixPath(path).suffix


def fetch(opener, url, limit=3_000_000):
    request = Request(url, headers={"User-Agent": AGENT, "Accept": "text/html, application/json, text/plain"})
    with opener.open(request, timeout=16) as response:
        mime = response.headers.get_content_type()
        if mime not in {"text/html", "application/xhtml+xml", "application/json", "text/plain"}:
            raise ValueError(f"Non-metadata response: {mime}.")
        content = response.read(limit + 1)
        if len(content) > limit:
            raise ValueError("Response exceeded the metadata size cap.")
        return response.geturl(), response.headers.get_content_type(), content


def github_index(source):
    parts = urlsplit(source["url"]).path.strip("/").split("/")
    if len(parts) != 2:
        raise ValueError("Expected a GitHub owner/repository index.")
    repo = "/".join(parts)
    api = f"https://api.github.com/repos/{repo}"
    opener = build_opener(ScopeRedirect("api.github.com"))
    _, _, raw = fetch(opener, api)
    default = json.loads(raw)["default_branch"]
    _, _, raw = fetch(opener, api + "/commits/" + default)
    revision = json.loads(raw)["sha"]
    _, _, raw = fetch(opener, api + "/git/trees/" + revision + "?recursive=1")
    tree = json.loads(raw)
    items = [
        {"path": x["path"], "kind": kind(x["path"]), "git_blob": x["sha"]}
        for x in tree["tree"] if x["type"] == "blob" and kind(x["path"])
    ]
    return {"source_id": source["id"], "index": source["url"], "revision": revision,
            "mode": "github_tree_metadata", "truncated": tree["truncated"],
            "files_in_tree": sum(x["type"] == "blob" for x in tree["tree"]), "assets": items,
            "scope": "One public default-branch tree; no asset bytes fetched."}


def html_index(source, depth, budget, seconds):
    source_id = source["id"]
    root = urldefrag(source["url"]).url
    allowed = host(root)
    opener = build_opener(ScopeRedirect(allowed))
    robots_path = urljoin(root, "/robots.txt")
    robots = RobotFileParser(robots_path)
    try:
        _, _, b = fetch(opener, robots_path)
        robots.parse(b.decode("utf-8", "replace").splitlines())
    except HTTPError as e:
        if e.code not in (404, 410):
            raise ValueError(f"Robots could not be checked: HTTP {e.code}.") from e
        robots.parse([])
    deadline = time.monotonic() + seconds
    queue, checked, pages = deque([(root, 0)]), set(), []
    assets, examples, failures = {}, {}, []
    while queue and len(checked) < budget and time.monotonic() < deadline:
        url, level = queue.popleft()
        if url in checked:
            continue
        checked.add(url)
        if not robots.can_fetch(AGENT, url):
            failures.append({"url": url, "reason": "robots disallow"})
            continue
        if url != root:
            time.sleep(.30)
        try:
            actual, mime, html = fetch(opener, url)
            if mime not in {"text/html", "application/xhtml+xml"}:
                failures.append({"url": url, "reason": "not HTML; body not indexed"})
                continue
            parser = Links()
            parser.feed(html.decode("utf-8", "replace"))
        except (ValueError, OSError) as exc:
            failures.append({"url": url, "reason": str(exc)[:180]})
            continue
        pages.append(actual)
        for href, title in parser.items:
            try:
                target = urldefrag(urljoin(actual, href)).url
                u = urlsplit(target)
                if u.scheme == "http" and host(target) == allowed:
                    target = u._replace(scheme="https").geturl()
                    u = urlsplit(target)
                if u.scheme not in {"https", "http"} or u.username or u.password or u.port:
                    continue
                asset = kind(target)
                # Metadata for externally linked assets is recorded, not fetched.
                if asset and (safe_in_scope(target, allowed) or host(target) in MEDIA_ORIGINS.get(source_id, set())):
                    assets.setdefault(target, {"kind": asset, "label": title[:160], "seen_on": actual})
                elif safe_in_scope(target, allowed) and page_allowed(source_id, target):
                    if target != actual:
                        examples.setdefault(target, {"label": title[:160], "seen_on": actual})
                    if level < depth and target not in checked:
                        queue.append((target, level + 1))
                elif u.scheme == "https" and host(target) == "github.com" and title:
                    examples.setdefault(target, {"label": title[:160], "seen_on": actual, "external": True})
            except ValueError:
                continue
    return {"source_id": source_id, "index": source["url"], "mode": "public_html_link_index",
            "depth": depth, "page_budget": budget, "seconds_budget": seconds, "pages": sorted(set(pages)),
            "linked_examples": [{"url": url, **item} for url, item in sorted(examples.items())],
            "assets": [{"url": url, **item} for url, item in sorted(assets.items())],
            "unvisited_link_count": len({url for url, _ in queue if url not in checked}),
            "failures": failures,
            "scope": "Link discovery within named origins; not exhaustive site contents, eligibility, rights or verification."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--depth", type=int, choices=(0, 1, 2), default=1)
    parser.add_argument("--pages-per-source", type=int, choices=range(1, 41), default=16)
    parser.add_argument("--source", action="append", default=[])
    parser.add_argument("--seconds-per-source", type=int, choices=range(15,121), default=75)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out must be a new file")
    sources = json.loads((ROOT / "database/schematic-sources.json").read_bytes())["sources"]
    ids = {s["id"] for s in sources}
    if set(args.source) - ids:
        parser.error("Unknown source ID")
    selected = [s for s in sources if not args.source or s["id"] in args.source]

    def crawl(source):
        try:
            if host(source["url"]) == "github.com":
                return github_index(source)
            result = html_index(source, args.depth, args.pages_per_source, args.seconds_per_source)
            if not result["pages"] and result["failures"] and all(
                item["reason"] != "robots disallow" for item in result["failures"]
            ):
                result = html_index(source, args.depth, args.pages_per_source, args.seconds_per_source)
            if source["id"] in SECONDARY_INDEX:
                extra = {**source, "url": SECONDARY_INDEX[source["id"]]}
                result["secondary_index"] = html_index(extra, args.depth, args.pages_per_source, args.seconds_per_source)
            return result
        except (ValueError, OSError, KeyError, TimeoutError) as exc:
            return {"source_id": source["id"], "index": source["url"], "mode": "blocked",
                    "reason": str(exc)[:200]}

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(crawl, selected))
    result = {"schema_version": 1, "observed_date": date.today().isoformat(), "sources": rows,
              "disclaimer": "Discovery metadata only. No design, photo, audio or firmware assets included."}
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    for item in rows:
        print(item["source_id"], item["mode"], len(item.get("pages", [])),
              len(item.get("linked_examples", [])), len(item.get("assets", [])), item.get("reason", ""))


if __name__ == "__main__":
    main()

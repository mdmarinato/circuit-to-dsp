"""Render a deterministic, read-only source case catalog (not playback library)."""
import argparse,json
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote,urlsplit
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_schematic_test_cases import validate
TARGET=ROOT/"web/source-catalog.html"
LABELS={"known_profile":"Known scoped profile","observed_review":"Observed, review required",
        "observed_blocked":"Observed, blocked","observed_dc":"Observed DC","observed_measurement":"Observed measurement","planned":"Planned"}
ORDER=("known_profile","observed_review","observed_blocked","observed_dc","observed_measurement","planned")
REPO="https://github.com/mdmarinato/circuit-to-dsp/blob/main/"
def render(registry,catalog,root=ROOT):
    src={v["id"]:v for v in registry["sources"]}
    if len(src)!=len(registry["sources"]):raise ValueError("Duplicate registered source.")
    cases=validate(catalog,set(src),root)
    counts=Counter(c["state"] for c in cases)
    html=['<!doctype html>','<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
          '<title>Circuit2DSP · Source case catalog</title>',
          '<style>:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#141b22;color:#e8eff2}body{max-width:74rem;margin:0 auto;padding:1.2rem;line-height:1.5}a{color:#8ed7df;overflow-wrap:anywhere}details{background:#202b35;border:1px solid #526271;border-radius:.4rem;padding:.8rem;margin:.6rem 0;overflow-wrap:anywhere}summary{cursor:pointer;font-weight:600}h1{line-height:1.15}h2{margin-top:2rem}strong{color:#fff}ul{padding-left:1.4rem}nav ul{display:flex;flex-wrap:wrap;gap:1rem;list-style:none;padding:0}code{overflow-wrap:anywhere}:focus-visible{outline:3px solid #8ed7df;outline-offset:3px}</style></head><body>',
          '<a href="circuit-studio.html">Circuit library / Studio</a><h1>Registered source case catalog</h1>',
          f'<p id="catalog-totals"><strong>{len(cases)} registered cases across {len(src)} sources.</strong> Each case is one source-backed record, not a count of playable profiles or hardware-certified circuits.</p>',
          '<p>Known scoped profiles are bounded references, not guarantees of a complete circuit. Review and blocked cases have unresolved gates. This catalog never activates playback, runs a model or exports DSP. Physical equivalence is not implied by any registry status.</p>',
          '<nav aria-label="Case status"><ul>']
    for state in ORDER:
        if counts[state]:html.append(f'<li><a href="#{state}">{escape(LABELS[state])}: {counts[state]}</a></li>')
    html+=['</ul></nav>','<main>']
    for state in ORDER:
        if not counts[state]:continue
        html.append(f'<section aria-labelledby="{state}"><h2 id="{state}">{escape(LABELS[state])} ({counts[state]})</h2>')
        for c in cases:
            if c["state"]!=state:continue
            html.append(f'<details id="case-{escape(c["id"])}" data-state="{state}"><summary>{escape(c["title"])}</summary>')
            html.append(f'<p><strong>Registered source:</strong> {escape(src[c["source_id"]]["title"])}</p>')
            for field,label in (("application","Scope"),("observed","Observed evidence"),("next_gate","Remaining gate"),("reuse","Reuse")):
                html.append(f'<p><strong>{label}:</strong> {escape(c[field])}</p>')
            html.append('<h3>Original source references</h3><ul>')
            for a in c["assets"]:
                url=a["url"];parsed=urlsplit(url)
                if any(ord(ch)<33 or ord(ch)==127 for ch in url) or parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password:
                    raise ValueError("Unsafe source reference URL.")
                title=a["format"]+((" · "+a["selector"]) if a.get("selector") else "")
                html.append(f'<li><a href="{escape(a["url"],quote=True)}" rel="noopener noreferrer" target="_blank">{escape(title)}</a>')
                if a.get("sha256"):html.append(f'<br><small>SHA-256 <code>{escape(a["sha256"])}</code></small>')
                html.append('</li>')
            html.append('</ul>')
            if c.get("repo_evidence"):
                html.append('<h3>Repository evidence (main after integration)</h3><ul>')
                for path in c["repo_evidence"]:
                    if not isinstance(path,str) or path.startswith("/") or "\\" in path or ".." in Path(path).parts:
                        raise ValueError("Unsafe repository evidence path.")
                    html.append(f'<li><a href="{REPO+quote(path,safe="/")}" rel="noopener noreferrer" target="_blank">{escape(path)}</a></li>')
                html.append('</ul>')
            html.append('</details>')
        html.append('</section>')
    html.append('</main><p><a href="circuit-studio.html">Return to Studio</a></p></body></html>')
    return "\n".join(html)+"\n"
def build():
    r=json.loads((ROOT/"database/schematic-sources.json").read_bytes())
    c=json.loads((ROOT/"database/schematic-test-cases.json").read_bytes())
    return render(r,c)
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--check",action="store_true");p=a.parse_args()
    content=build()
    if p.check:
        if TARGET.read_text()!=content:raise SystemExit("Source catalog page differs; regenerate.")
    else:TARGET.write_text(content)
    print("Registered source catalog page matches the validated registry.")

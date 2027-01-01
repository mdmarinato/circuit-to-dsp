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
# Explicit reviewed page mapping only; registry state alone never enables
# playback or creates a link to a DSP export.
SCOPED_PAGES={
    "len-popp-precision-adder":("scoped-adder.html","Open fixed Adder signal reference"),
    "len-popp-dual-attenuverter":("scoped-attenuverter.html","Open fixed Attenuverter signal reference"),
    "len-popp-bus-driver":("scoped-bus-driver.html","Open fixed Bus Driver signal reference"),
    "bmc062-simple-blend":("ideal-loaded-blend.html","Open generic ideal loaded-blend numerical reference"),
    "bmc047-balanced-outs":("ideal-balanced-coupling.html","Open generic ideal matched differential numerical reference"),
}
def render(registry,catalog,root=ROOT):
    src={v["id"]:v for v in registry["sources"]}
    if len(src)!=len(registry["sources"]):raise ValueError("Duplicate registered source.")
    cases=validate(catalog,set(src),root)
    counts=Counter(c["state"] for c in cases)
    html=['<!doctype html>','<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
          '<title>Circuit2DSP · Source case catalog</title>',
          '<style>'
          ':root{color-scheme:dark;font-family:system-ui,sans-serif;background:#141b22;color:#e8eff2;overflow-wrap:anywhere}'
          '*,*::before,*::after{box-sizing:border-box}'
          'body{width:100%;max-width:74rem;margin:0 auto;padding:1.2rem;line-height:1.5;min-width:0}'
          'a{color:#8ed7df;overflow-wrap:anywhere;word-break:break-word}'
          '#catalog-filter{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,15rem),1fr));gap:.65rem;min-width:0;max-width:100%;align-items:end}'
          '#catalog-filter p{grid-column:1/-1;margin:.25rem 0}'
          'label{display:flex;flex-direction:column;gap:.35rem;margin:0;min-width:0;max-width:100%}'
          'input,select,button{font:inherit;color:inherit;background:#243340;border:1px solid #8ba0ad;border-radius:.3rem;padding:.4rem;width:100%;min-width:0;max-width:100%}'
          '[hidden]{display:none!important}'
          'main,section,details,summary,nav,ul,li,p,h1,h2,h3{min-width:0;max-width:100%;overflow-wrap:anywhere;word-break:break-word}'
          'details{background:#202b35;border:1px solid #526271;border-radius:.4rem;padding:.8rem;margin:.6rem 0}'
          'summary{cursor:pointer;font-weight:600}h1{line-height:1.15}h2{margin-top:2rem}strong{color:#fff}ul{padding-left:1.4rem}'
          'nav ul{display:flex;flex-wrap:wrap;gap:1rem;list-style:none;padding:0}nav li{flex:0 1 auto;min-width:0;max-width:100%}'
          'code{white-space:normal;overflow-wrap:anywhere;word-break:break-word}'
          ':focus-visible{outline:3px solid #8ed7df;outline-offset:3px}'
          '@media(max-width:600px){body{padding:.85rem}#catalog-filter{grid-template-columns:minmax(0,1fr)}nav ul{gap:.45rem .85rem}}'
          '</style></head><body>',
          '<a href="circuit-studio.html">Circuit library / Studio</a><h1>Registered source case catalog</h1>',
          f'<p id="catalog-totals"><strong>{len(cases)} registered cases across {len(src)} sources.</strong> Each case is one source-backed record, not a count of playable profiles or hardware-certified circuits.</p>',
          '<p>Known scoped profiles are bounded references, not guarantees of a complete circuit. Review and blocked cases have unresolved gates. This catalog never activates playback, runs a model or exports DSP. Physical equivalence is not implied by any registry status.</p>',
          '<nav aria-label="Case status"><ul>']
    for state in ORDER:
        if counts[state]:html.append(f'<li><a href="#{state}">{escape(LABELS[state])}: {counts[state]}</a></li>')
    html+=['</ul></nav>', '<div id="catalog-filter" hidden role="group" aria-label="Filter registered cases">',
           '<label>Search <input id="catalog-query" type="search" autocomplete="off" placeholder="Title or evidence"></label>',
           '<label>Source <select id="catalog-source"><option value="">All sources</option>']
    for key,source in src.items():
        html.append(f'<option value="{escape(key,quote=True)}">{escape(source["title"])}</option>')
    html+=['</select></label>', '<label>Status <select id="catalog-state"><option value="">All statuses</option>']
    for state in ORDER:
        if counts[state]:html.append(f'<option value="{state}">{escape(LABELS[state])}</option>')
    html+=['</select></label><button id="catalog-clear" type="button">Clear filters</button>',
           '<p id="catalog-selection" role="status"></p></div>',
           '<p id="catalog-empty" hidden>No registered cases match these filters.</p><main>']
    for state in ORDER:
        if not counts[state]:continue
        html.append(f'<section aria-labelledby="{state}"><h2 id="{state}">{escape(LABELS[state])} ({counts[state]})</h2>')
        for c in cases:
            if c["state"]!=state:continue
            html.append(f'<details id="case-{escape(c["id"])}" data-state="{state}" data-source="{escape(c["source_id"],quote=True)}"><summary>{escape(c["title"])}</summary>')
            html.append(f'<p><strong>Registered source:</strong> {escape(src[c["source_id"]]["title"])}</p>')
            for field,label in (("application","Scope"),("observed","Observed evidence"),("next_gate","Remaining gate"),("reuse","Reuse")):
                html.append(f'<p><strong>{label}:</strong> {escape(c[field])}</p>')
            if c["id"] in SCOPED_PAGES:
                page,label=SCOPED_PAGES[c["id"]]
                if c["state"]!="observed_review" or not (root/"web"/page).is_file():
                    raise ValueError("Explicit scoped signal page mapping no longer matches the reviewed record.")
                html.append(f'<p><a class="scoped-reference" href="{page}">{escape(label)}</a> · bounded opt-in numerical reference, not complete hardware.</p>')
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
    html.append('</main><p><a href="circuit-studio.html">Return to Studio</a></p><script src="source-catalog-filter.js" defer></script></body></html>')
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

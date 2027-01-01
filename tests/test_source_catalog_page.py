from copy import deepcopy
from html.parser import HTMLParser
import json
from pathlib import Path
from unittest import TestCase
from scripts.build_source_catalog_page import build,render,TARGET,ROOT,SCOPED_PAGES
class CatalogParser(HTMLParser):
    def __init__(self):
        super().__init__();self.cards=[];self.tags=[];self.links=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.tags.append(tag)
        if tag=="details":self.cards.append((a["id"],a["data-state"]))
        if tag=="a":self.links.append(a.get("href"))
class SourceCatalogPageTests(TestCase):
    def test_page_matches_exact_registry_and_never_playback(self):
        raw=TARGET.read_text();self.assertEqual(raw,build())
        r=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        p=CatalogParser();p.feed(raw)
        self.assertEqual(set(p.cards),{("case-"+v["id"],v["state"]) for v in r["cases"]})
        self.assertEqual(len(p.cards),len(r["cases"]))
        self.assertEqual(p.tags.count("script"),1);self.assertIn('src="source-catalog-filter.js"',raw);self.assertNotIn("audio",p.tags);self.assertNotIn("form",p.tags)
        self.assertTrue(all(x.startswith(("https://","#")) or x=="circuit-studio.html" or x in {v[0] for v in SCOPED_PAGES.values()} for x in p.links))
        self.assertIn("Physical equivalence is not implied",raw)
        for identifier,(page,label) in SCOPED_PAGES.items():
            card=raw.split(f'id="case-{identifier}"',1)[1].split("</details>",1)[0]
            self.assertIn(f'href="{page}"',card)
            self.assertIn("not complete hardware",card)
        for identifier in ("len-popp-filter2","len-popp-wavefolder-v2","len-popp-switches"):
            card=raw.split(f'id="case-{identifier}"',1)[1].split("</details>",1)[0]
            self.assertNotIn('class="scoped-reference"',card)
    def test_escape_and_unsafe_url_refused(self):
        r=json.loads((ROOT/"database/schematic-sources.json").read_text())
        c=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        changed=deepcopy(c);changed["cases"][0]["title"]="<script>alert(1)</script>"
        page=render(r,changed)
        self.assertNotIn("<script>",page);self.assertIn("&lt;script&gt;",page)
        changed["cases"][0]["assets"][0]["url"]="javascript:alert(1)"
        with self.assertRaises(ValueError):render(r,changed)
        changed=deepcopy(c)
        next(v for v in changed["cases"] if v["id"]=="len-popp-bus-driver")["state"]="observed_blocked"
        with self.assertRaises(ValueError):render(r,changed)

    def test_balanced_card_links_generic_reference_without_promotion(self):
        catalog=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        row=next(x for x in catalog["cases"] if x["id"]=="bmc047-balanced-outs")
        self.assertEqual(row["state"],"observed_review")
        self.assertIn("no complete/playable module",row["observed"])
        self.assertIn("database/source-revision-audits/ideal-balanced-coupling-holdout-679.json",row["repo_evidence"])
        card=TARGET.read_text().split('id="case-bmc047-balanced-outs"',1)[1].split("</details>",1)[0]
        self.assertIn('href="ideal-balanced-coupling.html"',card)
        self.assertIn("not complete hardware",card)

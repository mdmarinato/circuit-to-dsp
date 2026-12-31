from copy import deepcopy
from html.parser import HTMLParser
import json
from pathlib import Path
from unittest import TestCase
from scripts.build_source_catalog_page import build,render,TARGET,ROOT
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
        self.assertTrue(all(x.startswith(("https://","#")) or x=="circuit-studio.html" for x in p.links))
        self.assertIn("Physical equivalence is not implied",raw)
    def test_escape_and_unsafe_url_refused(self):
        r=json.loads((ROOT/"database/schematic-sources.json").read_text())
        c=json.loads((ROOT/"database/schematic-test-cases.json").read_text())
        changed=deepcopy(c);changed["cases"][0]["title"]="<script>alert(1)</script>"
        page=render(r,changed)
        self.assertNotIn("<script>",page);self.assertIn("&lt;script&gt;",page)
        changed["cases"][0]["assets"][0]["url"]="javascript:alert(1)"
        with self.assertRaises(ValueError):render(r,changed)

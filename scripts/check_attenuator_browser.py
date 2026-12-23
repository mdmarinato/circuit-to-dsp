"""Check the native attenuator's topology-only report in both local Studio mounts."""

from hashlib import sha256
from http.server import HTTPServer
from pathlib import Path
import argparse
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from app import ConverterHandler
from test_kicad_attenuator import data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, help="Use a separately obtained native XML.")
    args = cli.parse_args()
    raw = args.source.read_bytes() if args.source else data()
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server, TemporaryDirectory() as work:
        fixture = Path(work) / "attenuator.xml"
        fixture.write_bytes(raw)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            subprocess.run(["node", "-e", BROWSER, f"http://127.0.0.1:{server.server_port}",
                            fixture, sha256(raw).hexdigest()], cwd=ROOT, timeout=80, check=True)
        finally:
            server.shutdown()


BROWSER = r"""
const {launchFactoryBrowser}=require('./scripts/factory_browser.cjs');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const [base,fixture,hash]=process.argv.slice(1);

(async()=>{
 const browser=await launchFactoryBrowser();
 try{
  for(const path of ['/','/circuit2vult/']){
   const page=await browser.newPage({acceptDownloads:true});
   const errors=[], conversions=[];
   page.on('pageerror',e=>errors.push(e.message));
   page.on('request',r=>{if(r.method()==='POST' && new URL(r.url()).pathname.endsWith('/convert'))
      conversions.push(r.url());});
   await page.goto(base+path);
   const uploaded=page.locator('#file');
   const state=s=>page.locator('#import-status[data-state="'+s+'"]').waitFor();
   await uploaded.setInputFiles('fixtures/factory/schmitt-oscillator.cir');
   await state('synth');
   const audio=page.locator('#generated-synth-audio');
   const before=await audio.getAttribute('src');
   await uploaded.setInputFiles(fixture);
   await state('review');
   assert.match(await page.locator('#msg').textContent(),/No audio model was generated/);
   const download=page.waitForEvent('download');
   await page.getByRole('button',{name:'Download attenuator pin evidence'}).click();
   const saved=await download;
   assert.equal(saved.suggestedFilename(),'attenuator-pin-evidence.json');
   const record=JSON.parse(fs.readFileSync(await saved.path(),'utf8'));
   assert.equal(record.source_sha256,hash);
   assert.equal(record.status,'topology_only');
   assert.equal(record.contacts.length,12);
   assert.equal(record.contacts.filter(c=>c.type==='passive+no_connect').length,2);
   assert.equal(await audio.getAttribute('src'),before);
   assert.deepEqual(conversions,[]);
   assert.deepEqual(errors,[]);
   console.log(JSON.stringify({mount:path,browser:browser.version(),source_sha256:hash,
     native_contacts:12,no_connects:2,conversion_requests:0,previous_preview:true}));
   await page.close();
  }
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
"""


if __name__ == "__main__":
    main()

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
    cli.add_argument("--model-output", type=Path, help="Retain actual browser downloads in a fresh directory.")
    args = cli.parse_args()
    if args.model_output:
        args.model_output.mkdir()
    raw = args.source.read_bytes() if args.source else data()
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server, TemporaryDirectory() as work:
        fixture = Path(work) / "attenuator.xml"
        fixture.write_bytes(raw)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            subprocess.run(["node", "-e", BROWSER, f"http://127.0.0.1:{server.server_port}",
                            fixture, sha256(raw).hexdigest(), str(args.model_output.resolve()) if args.model_output else ""],
                           cwd=ROOT, timeout=120, check=True)
        finally:
            server.shutdown()


BROWSER = r"""
const {launchFactoryBrowser}=require('./scripts/factory_browser.cjs');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const pathModule=require('node:path');
const [base,fixture,hash,outDir]=process.argv.slice(1);
const sha=data=>createHash('sha256').update(data).digest('hex');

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
   const apply=page.locator('#apply-attenuator');
   const jack=page.locator('#attenuator-input');
   const load=page.locator('#attenuator-load');
   assert.ok(await apply.isDisabled());
   const [left,right]=record.tip_options.map(option=>option.jack);
   await jack.selectOption(left);
   assert.ok(await apply.isDisabled());
   await load.fill('999');
   assert.ok(await apply.isDisabled());
   await load.fill('100000');
   assert.ok(await apply.isEnabled());

   // Cancel while delivery of a real, fully read response is held back.
   await page.evaluate(()=>{
     const native=window.fetch;
     window.fetch=async function(url,options){
       const response=await native(url,options);
       if(!options?.headers?.['X-KiCad-Attenuator'] || !window.holdAttenuator)return response;
       window.holdAttenuator=false;
       const captured=await response.json();
       return {ok:response.ok,json:()=>new Promise(resolve=>{
         window.finishOldAttenuator=()=>resolve(captured);
       })};
     };
     window.holdAttenuator=true;
   });
   await apply.click();
   await page.waitForFunction(()=>typeof window.finishOldAttenuator==='function');
   await page.locator('#cancel-upload').click();
   await state('canceled');
   assert.equal(await audio.getAttribute('src'),before);
   await jack.selectOption(right);
   await load.fill('1000000');
   await apply.click();
   await state('recognized');

   async function savedAs(button, transport){
     if(transport){
       const event=page.waitForEvent('download');
       await button.click();
       return fs.readFileSync(await (await event).path());
     }
     // Keep one real transport per artifact and mount. Chromium can suppress
     // a later automatic download from the same page; verify the exact Blob
     // emitted by subsequent button clicks without re-testing that quota.
     const bytes=await button.evaluate(async el=>{
       const click=HTMLAnchorElement.prototype.click;
       let href;
       HTMLAnchorElement.prototype.click=function(){
         if(this.href.startsWith('blob:'))href=this.href;
         else click.call(this);
       };
       try{el.click();}finally{HTMLAnchorElement.prototype.click=click;}
       if(!href)throw Error('The export button did not produce a Blob.');
       return Array.from(new Uint8Array(await (await fetch(href)).arrayBuffer()));
     });
     return Buffer.from(bytes);
   }
   async function checkedModel(input,output,ohms,transport=false){
     const manifest=JSON.parse(await savedAs(page.getByRole('button',{name:'Download applied model record'}),transport));
     const model=manifest.model;
     assert.deepEqual(manifest.topology,record);
     assert.equal(model.source_sha256,hash);
     assert.equal(model.input_jack,input);
     assert.equal(model.output_jack,output);
     assert.equal(model.load_ohms,ohms);
     assert.equal(await page.locator('#ctl [aria-label=RLOAD]').isDisabled(),true);
     assert.equal(await page.locator('#ctl input:enabled').count(),0);
     const source=await savedAs(page.locator('#download-vult'),transport);
     const netlist=await page.locator('#net').inputValue();
     assert.equal(sha(source),model.vult_sha256);
     assert.equal(sha(netlist),model.netlist_sha256);
     if(outDir){
       const stem=(path==='/'?'root':'prefix')+'-'+input+'-'+ohms;
       fs.writeFileSync(pathModule.join(outDir,stem+'.vult'),source);
       fs.writeFileSync(pathModule.join(outDir,stem+'.json'),JSON.stringify(manifest,null,2)+'\n');
       fs.writeFileSync(pathModule.join(outDir,stem+'.net'),netlist);
     }
     return model;
   }
   const second=await checkedModel(right,left,1000000,true);
   await page.evaluate(async()=>{
     window.finishOldAttenuator();
     await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
   });
   assert.equal((await checkedModel(right,left,1000000)).vult_sha256,second.vult_sha256);
   assert.equal(await audio.getAttribute('src'),null);

   let last;
   for(const [input,output,ohms] of [[left,right,100000],[left,right,1000000],[right,left,100000]]){
     await jack.selectOption(input);
     await load.fill(String(ohms));
     await apply.click();
     await state('recognized');
     last=await checkedModel(input,output,ohms);
     if(ohms===100000)assert.notEqual(last.vult_sha256,second.vult_sha256);
   }
   let browserGain;
   if((process.env.C2DSP_BROWSER||'chromium')==='chromium'){
     await page.locator('#audition-import').click();
     await page.waitForFunction(()=>document.querySelector('#audition-import').getAttribute('aria-pressed')==='true');
     const position=await page.evaluate(()=>rw);
     await page.waitForFunction(start=>rw-start>300,position);
     browserGain=await page.evaluate(()=>{
       let xy=0,xx=0;
       for(let i=0;i<300;i++){xy+=rin[i]*ring[i];xx+=rin[i]*rin[i];}
       return xy/xx;
     });
     assert.ok(Math.abs(browserGain-last.gain)<1e-6,'Wrong gain in active browser audition.');
     await page.locator('#audition-import').click();
   }
   assert.deepEqual(conversions,[]);
   // Editing the actual netlist starts a new generic circuit instead of
   // changing the fixed verified load while keeping its badge.
   await page.locator('#t2').click();
   await page.locator('#net').fill((await page.locator('#net').inputValue())+'\n');
   assert.ok(await page.locator('#attenuator-model').isHidden());
   assert.ok(await page.locator('#save-graph').isHidden());
   assert.ok(await page.locator('#ctl [aria-label=RLOAD]').isEnabled());
   assert.deepEqual(conversions,[]);
   assert.deepEqual(errors,[]);
   console.log(JSON.stringify({mount:path,browser:browser.version(),source_sha256:hash,
     native_contacts:12,no_connects:2,conversion_requests:0,previous_preview:true,browserGain}));
   await page.close();
  }
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
"""


if __name__ == "__main__":
    main()

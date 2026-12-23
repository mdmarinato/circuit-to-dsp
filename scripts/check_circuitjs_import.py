"""Exercise the native CircuitJS import, export and failure path in Studio."""

from http.server import HTTPServer
from pathlib import Path
import subprocess
import sys
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import ConverterHandler


JS = r"""
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const fs=require('node:fs');
const {execFileSync}=require('node:child_process');
const vm=require('node:vm');
const os=require('node:os');
const path=require('node:path');
const lz=require('lz-string');
const {launchFactoryBrowser}=require('./scripts/factory_browser.cjs');

const raw=fs.readFileSync('fixtures/falstad/relaxation-oscillator.ctz');
const text=lz.decompressFromEncodedURIComponent(raw.toString().trim());
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');

function measureFrequency(bytes) {
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'circuitjs-check-'));
 const file=path.join(temp,'Oscillator.vult');
 let compiled;
 try {
  fs.writeFileSync(file,bytes);
  compiled=execFileSync('node_modules/.bin/vultc',['-jscode','-samplerate','48000',file],{encoding:'utf8'});
 } finally {fs.rmSync(temp,{recursive:true,force:true});}
 const context={log:Math.log,exp:Math.exp};vm.runInNewContext(compiled,context);
 const init=Object.keys(context).find(key=>key.endsWith('_process_init'));
 const fn=context[init.replace(/_init$/,'')];
 const state=context[init]();
 let last=0,first=null,end,edges=0;
 for(let n=0;n<48000;n++){
  const value=fn(state,0);
  if(value>2.5&&last<=2.5){first??=n;end=n;edges++;}
  last=value;
 }
 assert.ok(edges>=8);
 return (edges-1)*48000/(end-first);
}
(async()=>{
 const browser=await launchFactoryBrowser();
 try{
  for(const mount of ['/','/circuit2vult/']){
   const page=await browser.newPage({acceptDownloads:true});
   const errors=[];
   await page.addInitScript(()=>{
    const create=AudioContext.prototype.createGain;
    AudioContext.prototype.createGain=function(){
     const gain=create.call(this),meter=this.createAnalyser();
     meter.fftSize=1024;
     gain.connect(meter);
     window.circuitjsMeter=meter;
     return gain;
    };
    window.circuitjsKeyEnergy=()=>{
     const meter=window.circuitjsMeter;
     if(!meter)return 0;
     const frames=new Float32Array(meter.fftSize);
     meter.getFloatTimeDomainData(frames);
     return frames.reduce((s,x)=>s+x*x,0)/frames.length;
    };
   });
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(process.argv[1]+mount);
   const input=page.locator('#file');
   const audio=page.locator('#generated-synth-audio');
   const status=state=>page.locator('#import-status[data-state="'+state+'"]').waitFor();
   const upload=(name,buffer)=>input.setInputFiles({name,buffer,mimeType:'application/octet-stream'});
   async function download(selector){
    const pending=page.waitForEvent('download');
    await page.locator(selector).click();
    const file=await pending;
    const filename=await file.path();
    return fs.readFileSync(filename);
   }
   await upload('unknown-name.ctz',raw);
   await status('synth');
   assert.match(await page.locator('#generated-synth-title').textContent(),/CircuitJS/);
   const record=JSON.parse(await download('#generated-synth-record'));
   assert.equal(record.source_sha256,sha(raw));
   assert.equal(record.reference,'catalog_nominal_settings');
   assert.equal(record.keyboard_scope,'mono_buffered_audio_2_transposed_steady_state');
   await page.getByRole('heading',{name:'Play buffered Audio 2'}).waitFor();
   assert.equal(sha(await download('#generated-voice-c')),record.voice_c_sha256);
   await page.locator('#generated-plugin-build summary').click();
   assert.match(await page.locator('#generated-plugin-scope').textContent(),/Audio 2.*CLAP/);
   assert.match(await page.locator('#generated-plugin-command').textContent(),/--schmitt .*circuitjs-oscillator\.ctz$/);
   assert.deepEqual(await download('#generated-plugin-circuit'),raw);
   assert.equal(record.channel_names.length,2);
   const audioFile=await download('#generated-synth-wav');
   assert.equal(sha(audioFile),record.wav_sha256);
   assert.equal(audioFile.readUInt16LE(22),2);
   const vult=await download('#generated-circuitjs-vult');
   const c=await download('#generated-synth-c');
   assert.equal(sha(c),record.c_sha256);
   assert.equal(sha(vult),record.vult_sha256);
   const nominalFrequency=measureFrequency(vult);
   assert.ok(Math.abs(nominalFrequency-40.5868)<.03);
   assert.deepEqual(vult,fs.readFileSync('web/references/falstad_oscillator.vult'));
   if((process.env.C2DSP_BROWSER||'chromium')==='chromium'){
    await audio.evaluate(el=>el.play());
    await page.waitForFunction(()=>document.querySelector('#generated-synth-audio').currentTime>.03);
    const keys=page.getByRole('group',{name:'Schmitt keyboard'});
    await keys.focus();
    await page.keyboard.down('a');
    const note=keys.getByRole('button',{name:'C4 (A)',exact:true});
    await note.and(page.locator('[aria-pressed="true"]')).waitFor();
    await page.waitForFunction(()=>window.circuitjsKeyEnergy()>.001);
    assert.ok(await audio.evaluate(el=>el.paused));
    await page.keyboard.up('a');
    await page.waitForFunction(()=>window.circuitjsKeyEnergy()<1e-8 &&
      !document.querySelector('#generated-keys button[aria-pressed=true]'));
   }
   const previousAudio=await audio.getAttribute('src');
   const previousLink=await page.locator('#generated-circuitjs-vult').getAttribute('href');
   await upload('changed-feedback.ctz',Buffer.from(lz.compressToEncodedURIComponent(
     text.replace('w 416 160 416 208 0','w 416 160 416 224 0'))));
   await status('failed');
   assert.equal(await audio.getAttribute('src'),previousAudio);
   assert.equal(await page.locator('#generated-circuitjs-vult').getAttribute('href'),previousLink);
   await upload('alternate-timing.circuitjs',Buffer.from(text.replace('3.9000000000000005e-8','7.8e-8')));
   await status('synth');
   const variant=JSON.parse(await download('#generated-synth-record'));
   assert.equal(variant.reference,'no_saved_trace_for_variant');
   assert.notEqual(variant.vult_sha256,record.vult_sha256);
   const alternate=await download('#generated-circuitjs-vult');
   const alternativeFrequency=measureFrequency(alternate);
   assert.ok(Math.abs(alternativeFrequency-nominalFrequency/2)<.03);
   assert.equal(await page.evaluate(href=>fetch(href).then(()=>true,()=>false),previousLink),false);
   await input.setInputFiles('fixtures/factory/schmitt-oscillator.cir');
   await status('synth');
   await page.waitForFunction(()=>document.querySelector('#generated-circuitjs-vult').hidden);
   assert.equal(await page.locator('#generated-circuitjs-vult').getAttribute('href'),null);
   assert.deepEqual(errors,[]);
   console.log(JSON.stringify({mount,browser:browser.version(),nominalHz:nominalFrequency,
     variantHz:alternativeFrequency,oldPreviewPreserved:true,variantMatchedSavedTrace:false}));
   await page.close();
  }
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
"""


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), ConverterHandler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            subprocess.run(["node", "-e", JS, f"http://127.0.0.1:{server.server_port}"],
                           cwd=ROOT, timeout=100, check=True)
        finally:
            server.shutdown()

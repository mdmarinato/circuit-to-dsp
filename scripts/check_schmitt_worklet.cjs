/* Local experimental browser-to-native qualification, never live output. */
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const {execFileSync} = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {launchFactoryBrowser} = require("./factory_browser.cjs");

const [url, source, out] = process.argv.slice(2);
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const host = new URL(url);
assert.equal(host.hostname, "127.0.0.1", "loopback only");
const fixture = fs.readFileSync(source);

function cases() {
  return [44100, 48000, 96000].flatMap(rate => [57, 69, 93].map(midi => {
    const windowStart = Math.ceil(.080 * rate);
    const release = windowStart + rate;
    const retrigger = release + Math.ceil(.030 * rate);
    const change = retrigger + 601, stop = change + 337;
    return {rate, midi, windowStart, length: stop + 257, events: [
      {frame:17, type:"on", note:0},
      {frame:426, type:"on", note:0}, // same pitch must not restart phase
      {frame:release, type:"off"},
      {frame:release+93, type:"off"}, // repeated release must not restart
      {frame:retrigger, type:"on", note:1},
      {frame:change, type:"on", note:0},
      {frame:change+1, type:"on", note:1}, // reject while old and new are blending
      {frame:stop, type:"reset"},
    ]};
  }));
}

function nativeSource() {
  return `#include <stdio.h>
#include <stdlib.h>
#include "voice.c"
int main(int argc, char **argv) {
    if (argc != 6 || sizeof(float) != 4) return 2;
    const int midi = atoi(argv[1]), rate = atoi(argv[2]), length = atoi(argv[3]);
    int release = atoi(argv[4]), retrigger = release + (int)ceil(.030 * rate);
    int change = retrigger + 601, stop = change + 337;
    FILE *file = fopen(argv[5], "wb");
    if (!file) return 3;
    SchmittKeys voice;
    SchmittNote note, other;
    if (!schmitt_keys_init(&voice, rate) ||
        !schmitt_keys_prepare(&note, midi, rate) ||
        !schmitt_keys_prepare(&other, midi == 57 ? 69 : 57, rate)) return 4;
    for (int i = 0; i < length; i++) {
        if ((i == 17 || i == 426 || i == change) && !schmitt_keys_on(&voice, &note)) return 5;
        if (i == retrigger && !schmitt_keys_on(&voice, &other)) return 6;
        if (i == change+1 && schmitt_keys_on(&voice, &other)) return 7;
        if (i == release || i == release+93) schmitt_keys_off(&voice);
        if (i == stop) schmitt_keys_reset(&voice);
        float sample = (float)schmitt_keys_next(&voice);
        if (fwrite(&sample, sizeof(sample), 1, file) != 1) return 8;
    }
    return fclose(file) != 0;
}
`;
}

(async()=>{
  const browser = await launchFactoryBrowser();
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(),"schmitt-worklet-"));
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(url);
    const response = await page.request.post(new URL("circuit-graph",url).href,
      {data: fixture, headers: {"Content-Type": "text/plain"}});
    assert.equal(response.status(), 200);
    const model = await response.json();
    assert.equal(model.source_sha256, hash(fixture));
    assert.equal(model.keyboard_sha256, hash(Buffer.from(model.keyboard_fourier_f32le,"base64")));
    assert.equal(model.voice_c_sha256, hash(model.voice_c_source));
    fs.writeFileSync(path.join(tmp,"voice.c"),model.voice_c_source);
    fs.writeFileSync(path.join(tmp,"oracle.c"),nativeSource());
    execFileSync("cc",["-std=c99","-O2","-Wall","-Wextra","-Werror","-ffp-contract=off","oracle.c","-lm","-o","oracle"],
      {cwd:tmp,timeout:30000});
    const worklet = new URL("schmitt-worklet.mjs",url).href;
    const dsp = new URL("schmitt-dsp.mjs",url).href;
    const testCases=cases(), points=[];
    for(const spec of testCases){
      const encoded = await page.evaluate(async ({spec,worklet,dsp,encoded})=>{
        // No real audio device, AudioContext or HTML media playback is used.
        const {prepareNote} = await import(dsp);
        const raw=Uint8Array.from(atob(encoded), x=>x.charCodeAt(0));
        const data=new DataView(raw.buffer);
        const partials=Array.from({length:raw.length/4},(_,i)=>data.getFloat32(4*i,true));
        const context=new OfflineAudioContext(1,spec.length,spec.rate);
        if(!context.audioWorklet) throw Error("OfflineAudioContext.audioWorklet unavailable.");
        await context.audioWorklet.addModule(worklet);
        const notes=[spec.midi,spec.midi===57?69:57].map(m=>prepareNote(partials,m,spec.rate));
        const node=new AudioWorkletNode(context,"schmitt-local-offline",{
          numberOfInputs:0,numberOfOutputs:1,outputChannelCount:[1],
          processorOptions:{notes,events:spec.events},
        });
        const error=new Promise((_, reject)=>node.addEventListener("processorerror",
          ()=>reject(Error("Offline Worklet processor failed.")),{once:true}));
        node.connect(context.destination);
        const audio=await Promise.race([context.startRendering(),error]);
        const words=new Uint8Array(4*spec.length), out=new DataView(words.buffer);
        audio.getChannelData(0).forEach((x,i)=>out.setFloat32(4*i,x,true));
        let base64="";
        for(let i=0;i<words.length;i+=12288)base64+=btoa(String.fromCharCode(...words.subarray(i,i+12288)));
        return base64;
      },{spec,worklet,dsp,encoded:model.keyboard_fourier_f32le});
      const actual=Buffer.from(encoded,"base64");
      assert.equal(actual.length,spec.length*4);
      const native=path.join(tmp,"render.f32");
      execFileSync(path.join(tmp,"oracle"),[spec.midi,spec.rate,spec.length,spec.windowStart+spec.rate,native].map(String),
        {timeout:30000});
      const expected=fs.readFileSync(native);
      assert.equal(actual.length,expected.length);
      let max=0, sum=0, different=0, peak=0;
      for(let i=0;i<actual.length;i+=4){
        const x=actual.readFloatLE(i), y=expected.readFloatLE(i);
        assert.ok(Number.isFinite(x) && Number.isFinite(y));
        if(x!==y)different++;
        peak=Math.max(peak,Math.abs(x));
        const absolute=Math.abs(x-y);
        max=Math.max(max,absolute);
        sum+=absolute*absolute;
      }
      const rms=Math.sqrt(sum/spec.length);
      assert.ok(peak>.05 && peak<.421, `unexpected level: ${peak}`);
      assert.ok(max<=1e-7 && rms<=1e-8,JSON.stringify({spec,max,rms}));
      assert.ok(actual.readFloatLE(17*4)===0,"attack starts at zero (either sign)");
      const off=spec.windowStart+spec.rate+Math.ceil(.018*spec.rate);
      assert.equal(actual.readFloatLE(off*4),0,"release ends on its exact frame");
      const stop=spec.events.at(-1).frame;
      assert.ok(actual.subarray(stop*4).every(byte=>byte===0),"panic zeroes all remaining audio");
      const file=`schmitt-${spec.rate}-midi${spec.midi}.f32`;
      // Keep one coherent, steady second for the independent spectrum audit.
      fs.writeFileSync(path.join(out,file),actual.subarray(4*spec.windowStart,4*(spec.windowStart+spec.rate)),{flag:"wx"});
      points.push({rate:spec.rate,midi:spec.midi,frames:spec.length,max,rms,different,peak,file});
    }
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({browser:browser.version(),mount:host.pathname,scope:"offline_only",
      live_device:false,source:model.source_sha256,coefficients:model.keyboard_sha256,points},null,2));
  } finally {
    try { await browser.close(); } finally { fs.rmSync(tmp,{recursive:true,force:true}); }
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

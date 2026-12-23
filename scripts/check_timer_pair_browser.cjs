/* Exercise authored two-timer intake, preview, provenance and rejection through Studio. */
const assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const {execFileSync}=require("node:child_process");
const fs=require("node:fs");
const path=require("node:path");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
const [url,fixture]=process.argv.slice(2);
assert.ok(url&&fixture,"Pass loopback URL and the authored test fixture");
assert.ok(["127.0.0.1","localhost","[::1]"].includes(new URL(url).hostname));
const source=fs.readFileSync(fixture);
const original=source.toString("ascii");
assert.ok(original.includes("pulse_timing clock out"));
const negative=Buffer.from(original.replace("pulse_timing clock out","pulse_timing timing out"));
assert.notDeepEqual(source,negative);
const sha=x=>createHash("sha256").update(x).digest("hex");

function inspectWav(data,record) {
  assert.equal(data.toString("ascii",0,4),"RIFF");
  assert.equal(data.toString("ascii",8,12),"WAVE");
  assert.equal(data.readUInt32LE(4)+8,data.length);
  let fmt,pcm;
  for(let i=12;i+8<=data.length;){
    const tag=data.toString("ascii",i,i+4), n=data.readUInt32LE(i+4), pos=i+8;
    assert.ok(pos+n<=data.length);
    if(tag==="fmt "){
      assert.ok(!fmt&&n>=16);
      fmt=[data.readUInt16LE(pos),data.readUInt16LE(pos+2),data.readUInt32LE(pos+4),
        data.readUInt32LE(pos+8),data.readUInt16LE(pos+12),data.readUInt16LE(pos+14)];
    }
    if(tag==="data"){
      assert.ok(!pcm);
      pcm=data.subarray(pos,pos+n);
    }
    i=pos+n+n%2;
  }
  assert.deepEqual(fmt,[1,1,record.sample_rate_hz,record.sample_rate_hz*2,2,16]);
  assert.ok(Number.isFinite(record.duration_s)&&record.duration_s>0&&record.duration_s<=10);
  assert.equal(pcm.length,2*Math.round(record.sample_rate_hz*record.duration_s));
  let peak=0,e=0;
  for(let i=0;i<pcm.length;i+=2){
    const x=pcm.readInt16LE(i)/32768;
    peak=Math.max(peak,Math.abs(x));e+=x*x;
  }
  const frames=pcm.length/2,rms=Math.sqrt(e/frames);
  assert.ok(peak<.99 && rms>.01,JSON.stringify({peak,rms}));
  return {frames,peak,rms};
}

(async()=>{
  const browser=await launchFactoryBrowser();
  try{
    const p=await browser.newPage({acceptDownloads:true});
    p.setDefaultTimeout(15000);
    const errors=[];
    p.on("pageerror",error=>errors.push(error.message));
    await p.goto(url);
    const nativeNet=p.locator("#net"), status=p.locator("#msg");
    const panel=p.locator("#generated-synth"), audio=p.locator("#generated-synth-audio");
    const initial=await nativeNet.inputValue();
    assert.ok(initial.trim().length>0);
    async function upload(name,buffer){
      const chooser=p.waitForEvent("filechooser");
      await p.locator("#convert-file").click();
      await (await chooser).setFiles({name,mimeType:"text/plain",buffer});
    }
    async function download(selector,suffix){
      const pending=p.waitForEvent("download");
      await p.locator(selector).click();
      const file=await pending;
      assert.ok(file.suggestedFilename().endsWith(suffix),file.suggestedFilename());
      const local=await file.path();
      return {name:file.suggestedFilename(),bytes:fs.readFileSync(local),local};
    }
    await upload(path.basename(fixture),source);
    await panel.waitFor();
    await audio.waitFor();
    await p.waitForFunction(()=>document.querySelector("#generated-synth-audio").readyState>=1);
    for(const selector of ["#generated-keys","#generated-voice-c","#generated-dry","#generated-compressor-source","#generated-bridge-netlist"])
      assert.ok(await p.locator(selector).isHidden(),selector);
    assert.equal((await p.locator("#generated-synth-title").textContent()).trim(),"Generated two-timer oscillator");
    assert.match(await status.textContent(),/Two-timer topology recognized\./);
    assert.ok(await audio.evaluate(x=>x.paused),"preview does not autoplay");
    assert.equal(await nativeNet.inputValue(),initial);
    const wav=await download("#generated-synth-wav",".wav");
    const code=await download("#generated-synth-c",".c");
    const recordFile=await download("#generated-synth-record",".json");
    assert.equal(recordFile.name,"two-timer-conversion.json");
    const record=JSON.parse(recordFile.bytes.toString());
    assert.equal(record.kind,"generated_timer_pair");
    assert.equal(record.sample_rate_hz,48000);
    assert.equal(record.duration_s,2);
    assert.equal(wav.name,"two-timer-preview.wav");
    assert.equal(code.name,"two-timer-audio.c");
    assert.equal(record.source_sha256,sha(source));
    assert.equal(record.wav_sha256,sha(wav.bytes));
    assert.equal(record.c_sha256,sha(code.bytes));
    for(const key of ["wav","c_source","keyboard_fourier_f32le","voice_c_source","dry_wav"])
      assert.ok(!(key in record), key);
    const wave=inspectWav(wav.bytes,record);
    assert.ok(Math.abs(await audio.evaluate(x=>x.duration)-record.duration_s)<.001);
    execFileSync(process.env.CC||"cc",["-std=c99","-Wall","-Wextra","-Werror","-fsyntax-only","-x","c",code.local]);
    await audio.evaluate(x=>x.play());
    await p.waitForFunction(()=>document.querySelector("#generated-synth-audio").currentTime>.03);

    const refused=p.waitForResponse(res=>res.url().endsWith("/circuit-graph")&&res.request().method()==="POST");
    await upload("swapped-trigger.cir",negative);
    assert.equal((await refused).status(),422);
    await p.waitForFunction(()=>["failed","unsupported"].includes(document.querySelector("#import-status").dataset.state));
    const rejection=await status.textContent();
    assert.ok(rejection.trim());
    await panel.waitFor({state:"hidden"});
    assert.ok(await audio.evaluate(x=>x.paused&&!x.hasAttribute("src")));
    for(const selector of ["#generated-synth-wav","#generated-synth-c","#generated-synth-record"])
      assert.equal(await p.locator(selector).getAttribute("href"),null);
    assert.equal(await nativeNet.inputValue(),initial);
    await upload("repeat-two-timer.cir",source);
    await panel.waitFor();
    assert.deepEqual((await download("#generated-synth-wav",".wav")).bytes,wav.bytes);

    // A response with valid shape but invalid WAV hash may not expose old or new media.
    const pattern="**/circuit-graph";
    await p.route(pattern,async route=>{
      const response=await route.fetch();
      const model=await response.json();
      model.wav_sha256="0".repeat(64);
      await route.fulfill({response,json:model});
    });
    await upload("tampered-timer-record.cir",source);
    await status.getByText(/did not match their conversion record/i).waitFor();
    await panel.waitFor({state:"hidden"});
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({browser:browser.version(),kind:record.kind,wave,
      wav:wav.name,wav_sha256:sha(wav.bytes),c:code.name,c_sha256:sha(code.bytes),rejection},null,2));
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

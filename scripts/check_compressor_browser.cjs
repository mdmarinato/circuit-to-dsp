/* Local Chromium coverage of the compressor's dry/wet Studio workflow. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const os=require("node:os");
const path=require("node:path");
const {createHash}=require("node:crypto");
const {execFileSync}=require("node:child_process");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
const [url,fixture]=process.argv.slice(2);
assert.ok(["127.0.0.1","localhost","[::1]"].includes(new URL(url).hostname));
const source=fs.readFileSync(fixture);
const sha=x=>createHash("sha256").update(x).digest("hex");

function rms(wav) {
  assert.equal(wav.subarray(0,4).toString(),"RIFF");
  assert.equal(wav.subarray(8,12).toString(),"WAVE");
  assert.equal(wav.readUInt16LE(22),1);
  assert.equal(wav.readUInt32LE(24),48000);
  assert.equal(wav.readUInt16LE(34),16);
  assert.equal(wav.length,192044);
  let total=0;
  for(let i=44;i<wav.length;i+=2)total+=(wav.readInt16LE(i)/32768)**2;
  return Math.sqrt(total/96000);
}

function compareC(code, dryPcm, wetPcm) {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"c2d-compressor-"));
  try {
    const harness=path.join(dir,"harness.c"), program=path.join(dir,"check");
    fs.writeFileSync(path.join(dir,"compressor.c"),fs.readFileSync(code));
    fs.writeFileSync(harness,`#include <stdio.h>
#include "compressor.c"
int main(void) {
  CompressorState s;
  if (!compressor_init(&s,48000)) return 1;
  int lo, hi;
  while ((lo=getchar())!=EOF && (hi=getchar())!=EOF) {
    const int encoded=lo+(hi<<8);
    const int x=encoded>=32768?encoded-65536:encoded;
    const unsigned y=(unsigned)(int)floor(32768*compressor_next(&s,x/32768.0)+0.5);
    if (putchar(y&255)==EOF || putchar((y>>8)&255)==EOF) return 1;
  }
  return 0;
}`);
    execFileSync(process.env.CC || "cc",["-std=c99","-Wall","-Wextra","-Werror",
      harness,"-lm","-o",program]);
    const expected=execFileSync(program,{input:dryPcm});
    assert.equal(expected.length,wetPcm.length);
    let worst=0;
    for(let i=0;i<expected.length;i+=2)
      worst=Math.max(worst,Math.abs(expected.readInt16LE(i)-wetPcm.readInt16LE(i)));
    assert.ok(worst<=1,`browser/C error: ${worst} LSB`);
    return worst;
  } finally {
    fs.rmSync(dir,{recursive:true,force:true});
  }
}

(async()=>{
  const browser=await launchFactoryBrowser();
  try{
    const page=await browser.newPage({acceptDownloads:true});
    const errors=[];
    page.on("pageerror",error=>errors.push(error.message));
    page.setDefaultTimeout(9000);
    await page.goto(url);
    const upload=(name,buffer)=>page.locator("#file").setInputFiles({name,mimeType:"text/plain",buffer});
    const get=async selector=>{
      const pending=page.waitForEvent("download");
      await page.locator(selector).click();
      const file=await pending;
      return await file.path();
    };
    await upload("feedforward-compressor.cir",source);
    await page.getByRole("heading",{name:"Generated feed-forward compressor"}).waitFor();
    const dryAudio=page.locator("#generated-dry-audio");
    const wetAudio=page.locator("#generated-synth-audio");
    await page.waitForFunction(()=>["generated-dry-audio","generated-synth-audio"]
      .every(id=>document.getElementById(id).duration===2));
    assert.ok(await dryAudio.evaluate(el=>el.paused));
    assert.ok(await wetAudio.evaluate(el=>el.paused));
    await dryAudio.evaluate(el=>el.play());
    await page.waitForFunction(()=>document.getElementById("generated-dry-audio").currentTime>.05);
    await wetAudio.evaluate(el=>el.play());
    await page.waitForFunction(()=>document.getElementById("generated-synth-audio").currentTime>.05);
    assert.ok(await dryAudio.evaluate(el=>el.paused));

    const dry=fs.readFileSync(await get("#generated-dry-wav"));
    const wet=fs.readFileSync(await get("#generated-synth-wav"));
    const record=JSON.parse(fs.readFileSync(await get("#generated-synth-record")));
    const code=await get("#generated-synth-c");
    assert.equal(record.source_sha256,sha(source));
    assert.equal(record.dry_wav_sha256,sha(dry));
    assert.equal(record.wav_sha256,sha(wet));
    assert.equal(record.c_sha256,sha(fs.readFileSync(code)));
    assert.equal(record.ratio,4);
    assert.ok(rms(dry)>.4 && rms(wet)>.18 && rms(wet)<.55*rms(dry));
    execFileSync(process.env.CC || "cc",["-std=c99","-Wall","-Wextra","-Werror",
      "-fsyntax-only","-x","c",code]);
    // A genuine WAV with an odd-length, padded metadata chunk. Dry must
    // preserve even these bytes and the local operation must not contact the server.
    const metadata=Buffer.from([74,85,78,75,1,0,0,0,42,0]);
    const userWav=Buffer.concat([dry.subarray(0,36),metadata,dry.subarray(36)]);
    userWav.writeUInt32LE(userWav.length-8,4);
    let inputRequests=0;
    page.on("request",request=>{if(/^https?:/.test(request.url()))inputRequests++;});
    const input=page.locator("#generated-input-wav");
    const choose=buffer=>input.setInputFiles({name:"my take.wav",mimeType:"audio/wav",buffer});
    await choose(userWav);
    await page.locator("#generated-input-status").getByText(/Ready · my take/).waitFor();
    assert.equal(inputRequests,0);
    const userDry=fs.readFileSync(await get("#generated-dry-wav"));
    const userWet=fs.readFileSync(await get("#generated-synth-wav"));
    const userRecord=JSON.parse(fs.readFileSync(await get("#generated-synth-record")));
    assert.deepEqual(userDry,userWav);
    assert.ok(rms(userWet) < .55*rms(dry));
    assert.equal(userRecord.scope,"generic_compressor_local_wav");
    assert.equal(userRecord.dry_wav_sha256,sha(userWav));
    assert.equal(userRecord.wav_sha256,sha(userWet));
    assert.equal(userRecord.source_sha256,record.source_sha256);
    assert.equal(userRecord.c_sha256,record.c_sha256);
    const maxPcmError=compareC(code,dry.subarray(44),userWet.subarray(44));
    const incompatible=Buffer.from(userWav);
    incompatible.writeUInt32LE(88200,24);
    incompatible.writeUInt32LE(176400,28);
    await choose(incompatible);
    await page.locator("#generated-input-status").getByText(/previous audio pair/).waitFor();
    assert.equal(inputRequests,0);
    assert.deepEqual(fs.readFileSync(await get("#generated-synth-wav")),userWet);
    await page.getByRole("button",{name:"Use test signal"}).click();
    await page.locator("#generated-input-status").getByText(/Test signal restored/).waitFor();
    assert.deepEqual(fs.readFileSync(await get("#generated-synth-wav")),wet);

    // Opposite timelines reveal accidental shared detector state or swaps.
    // Read the exact Blob behind each link without exceeding download quotas.
    const stereoPcm=Buffer.alloc((dry.length-44)*2);
    const right=Buffer.alloc((dry.length-44));
    for(let offset=0;offset<right.length;offset+=2){
      const sample=offset<48000?0:Math.round(29000*Math.sin(offset*.031));
      right.writeInt16LE(sample,offset);
      stereoPcm.writeInt16LE(dry.readInt16LE(44+offset),2*offset);
      stereoPcm.writeInt16LE(sample,2*offset+2);
    }
    const stereo=Buffer.concat([dry.subarray(0,44),stereoPcm]);
    stereo.writeUInt32LE(stereo.length-8,4);
    stereo.writeUInt16LE(2,22);stereo.writeUInt32LE(192000,28);
    stereo.writeUInt16LE(4,32);stereo.writeUInt32LE(stereoPcm.length,40);
    const blob=async selector=>Buffer.from(await page.locator(selector).evaluate(async el=>
      Array.from(new Uint8Array(await (await fetch(el.href)).arrayBuffer()))));
    await input.setInputFiles({name:"stereo take.wav",mimeType:"audio/wav",buffer:stereo});
    await page.locator("#generated-input-status").getByText(/Ready · stereo take/).waitFor();
    assert.match(await page.locator("#generated-audio-scope").textContent(),/dual mono/);
    const stereoDry=await blob("#generated-dry-wav"), stereoWet=await blob("#generated-synth-wav");
    const stereoRecord=JSON.parse(await blob("#generated-synth-record"));
    assert.equal(inputRequests,0);
    assert.deepEqual(stereoDry,stereo);
    assert.equal(stereoWet.length,stereo.length);
    assert.equal(stereoWet.readUInt16LE(22),2);
    assert.equal(stereoWet.readUInt32LE(28),192000);
    assert.equal(stereoWet.readUInt16LE(32),4);
    assert.equal(stereoRecord.channels,2);
    assert.equal(stereoRecord.duration_s,2);
    assert.equal(stereoRecord.audio_processing,"dual_mono");
    assert.equal(stereoRecord.dry_wav_sha256,sha(stereoDry));
    assert.equal(stereoRecord.wav_sha256,sha(stereoWet));
    assert.equal(stereoRecord.source_sha256,record.source_sha256);
    assert.equal(stereoRecord.c_sha256,record.c_sha256);
    const leftWet=Buffer.alloc(right.length),rightWet=Buffer.alloc(right.length);
    for(let offset=0;offset<right.length;offset+=2){
      leftWet.writeInt16LE(stereoWet.readInt16LE(44+2*offset),offset);
      rightWet.writeInt16LE(stereoWet.readInt16LE(46+2*offset),offset);
    }
    const stereoErrors=[compareC(code,dry.subarray(44),leftWet),compareC(code,right,rightWet)];
    await page.getByRole("button",{name:"Use test signal"}).click();
    await page.locator("#generated-input-status").getByText(/Test signal restored/).waitFor();

    // A late local read must not recreate the panel after a new circuit.
    await page.evaluate(()=>{
      const native=File.prototype.arrayBuffer;
      File.prototype.arrayBuffer=function(){
        if(this.name!=="my take.wav")return native.call(this);
        return new Promise(resolve=>{window.releaseWavRead=()=>resolve(native.call(this));});
      };
    });
    await choose(userWav);
    await page.waitForFunction(()=>typeof window.releaseWavRead==="function");
    await upload("reversed-current.cir",Buffer.from(source.toString().replace("Bcharge 0 env","Bcharge env 0")));
    await page.locator("#msg").getByText(/unsupported compressor/i).waitFor();
    await page.locator("#generated-synth").waitFor();
    assert.deepEqual(fs.readFileSync(await get("#generated-synth-wav")),wet);
    const next=fs.readFileSync(path.join(path.dirname(fixture),"schmitt-oscillator.cir"));
    await upload("replacement-schmitt.cir",next);
    await page.locator('#import-status[data-state="synth"]').waitFor();
    await page.evaluate(()=>window.releaseWavRead());
    assert.ok(await dryAudio.evaluate(el=>el.paused&&!el.hasAttribute("src")));
    assert.match(await page.locator("#generated-synth-title").textContent(),/Schmitt/);
    const replacementHref=await wetAudio.getAttribute("src");

    await page.route("**/circuit-graph",async route=>{
      const response=await route.fetch();
      const model=await response.json();
      model.dry_wav_sha256="0".repeat(64);
      await route.fulfill({response,json:model});
    });
    await upload("original-again.cir",source);
    await page.locator("#msg").getByText(/did not match their conversion record/i).waitFor();
    await page.locator("#generated-synth").waitFor();
    assert.equal(await wetAudio.getAttribute("src"),replacementHref);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({browser:browser.version(),dry_rms:rms(dry),wet_rms:rms(wet),
      local_wav_c_max_error_lsb:maxPcmError, local_wav_frames:(userWet.length-44)/2,
      stereo_c_max_error_lsb:stereoErrors,stereo_frames:(stereoWet.length-44)/4,
      duration_s:record.duration_s, dry_sha256:sha(dry), wet_sha256:sha(wet)},null,2));
  }finally{
    await browser.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

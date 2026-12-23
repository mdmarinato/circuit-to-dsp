/* Round-trip the musician's WAV through ordinary Studio and compare its downloaded C99. */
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
const effect=t=>1.8*(-Math.expm1(-t/.035))+.85*(-Math.expm1(-t/.65));
const probe=Array.from({length:24000},(_,i)=>i%8<4 ? -656 : 656);
function build(t,pcm,first){
  const prefix=Buffer.alloc(54);
  prefix.write("RIFF",0);prefix.write("WAVEfmt ",8);prefix.write("JUNK",36);prefix.write("data",46);
  for(const [off,value] of [[16,16],[24,48000],[28,96000],[40,1]])prefix.writeUInt32LE(value,off);
  for(const [off,value] of [[20,1],[22,1],[32,2],[34,16]])prefix.writeUInt16LE(value,off);
  prefix[44]=42;
  // Two seconds after the signed extreme to wash out before conditioning.
  const p=Buffer.alloc((1+96000+Math.round(t*48000)+probe.length)*2);
  p.writeInt16LE(first);
  const start=96001;
  for(let i=start;i<p.length/2;i++)
    p.writeInt16LE(i<start+t*48000?(i%8<4?-pcm:pcm):probe[i-start-Math.round(t*48000)],2*i);
  prefix.writeUInt32LE(p.length,50);prefix.writeUInt32LE(46+p.length,4);
  return {bytes:Buffer.concat([prefix,p]),pcm:p,probeOffset:start+Math.round(t*48000),first};
}
const loud=build(.09,29491,-32768);
const long=build(.9,Math.round(29491*effect(.09)/effect(.9)),32767);

(async()=>{
  const browser=await launchFactoryBrowser(), dir=fs.mkdtempSync(path.join(os.tmpdir(),"c2d-leveler-"));
  try{
    const context=await browser.newContext({acceptDownloads:true});
    const page=await context.newPage();
    page.setDefaultTimeout(9000);
    const errors=[];
    page.on("pageerror",error=>errors.push(error.message));
    await page.goto(url);
    const upload=(name,buffer)=>page.locator("#file").setInputFiles({name,buffer,mimeType:"text/plain"});
    const choose=(name,buffer)=>page.locator("#generated-input-wav").setInputFiles({name,buffer,mimeType:"audio/wav"});
    const status=regex=>page.locator("#generated-input-status").getByText(regex).waitFor();
    const get=async selector=>{
      const pending=page.waitForEvent("download");
      await page.locator(selector).click();
      const file=await pending;
      return {bytes:fs.readFileSync(await file.path()),name:file.suggestedFilename()};
    };
    // Reserve actual download clicks for the first pair(s), where filename
    // and download semantics matter. Chromium rate-limits rapid bursts of
    // Blob link navigations; read the same object URLs for repeat assertions.
    const getBlob=async selector=>{
      const value=await page.locator(selector).evaluate(async a=>({
        data:Array.from(new Uint8Array(await (await fetch(a.href)).arrayBuffer())),
        name:a.download,
      }));
      return {bytes:Buffer.from(value.data),name:value.name};
    };
    const downloadWet=(read=getBlob)=>read("#generated-synth-wav").then(x=>x.bytes);
    const record=(read=getBlob)=>read("#generated-synth-record").then(x=>JSON.parse(x.bytes));
    const restore=()=>page.getByRole("button",{name:"Use test signal"}).click();
    const heading=page.getByRole("heading",{name:"Generated two-reservoir leveler"});
    await upload("leveler.cir",source);
    await heading.waitFor();
    const demo=await downloadWet(get), demoDry=(await get("#generated-dry-wav")).bytes;
    const demoRecord=await record(get), code=(await get("#generated-synth-c")).bytes;
    assert.equal(demoRecord.source_sha256,sha(source));
    assert.equal(demoRecord.c_sha256,sha(code));
    fs.writeFileSync(path.join(dir,"leveler.c"),code);
    fs.writeFileSync(path.join(dir,"oracle.c"),`#include <stdio.h>
#include "leveler.c"
int main(void) {
  Leveler s;
  if (!leveler_init(&s,48000)) return 1;
  int lo, hi;
  while ((lo=getchar())!=EOF && (hi=getchar())!=EOF) {
    const int u=lo+(hi<<8), x=u>=32768?u-65536:u;
    const unsigned y=(unsigned)(int)floor(32768*leveler_next(&s,x/32768.0)+0.5);
    if (putchar(y&255)==EOF || putchar((y>>8)&255)==EOF) return 1;
  }
  return 0;
}
`);
    const program=path.join(dir,"check");
    execFileSync(process.env.CC||"cc",["-std=c99","-Wall","-Wextra","-Werror","oracle.c","-lm","-o",program],{cwd:dir});
    let requests=0;
    page.on("request",req=>{if(/^https?:/.test(req.url()))requests++;});
    const audios=page.locator("#generated-dry-audio, #generated-synth-audio");
    const paused=()=>audios.evaluateAll(els=>els.every(el=>el.paused));
    async function checkRender(name,input,read=getBlob){
      await choose(name,input.bytes);
      await status(/Ready/);
      const dry=await read("#generated-dry-wav"), wet=await read("#generated-synth-wav");
      const rec=await record(read), y=wet.bytes.subarray(44);
      assert.match(dry.name,/-user-dry\.wav$/);assert.match(wet.name,/-user-wet\.wav$/);
      assert.deepEqual(dry.bytes,input.bytes);
      assert.equal(rec.scope,"two_reservoir_leveler_local_wav");
      assert.equal(rec.duration_s,input.pcm.length/96000);
      for(const [field,bytes] of [["source_sha256",source],["c_sha256",code],
        ["dry_wav_sha256",dry.bytes],["wav_sha256",wet.bytes]])assert.equal(rec[field],sha(bytes));
      assert.equal(y.readInt16LE(0),input.first);
      const oracle=execFileSync(program,{input:input.pcm});
      assert.equal(y.length,oracle.length);
      let error=0;
      for(let i=0;i<y.length;i+=2)error=Math.max(error,Math.abs(y.readInt16LE(i)-oracle.readInt16LE(i)));
      assert.ok(error<=1,`Browser/C mismatch: ${error} LSB`);
      assert.ok(await paused());
      return {out:wet.bytes,error};
    }
    const A=await checkRender("short.wav",loud,get), B=await checkRender("long.wav",long);
    const obs=(file,test,time)=>Math.abs(file.out.readInt16LE(44+2*(test.probeOffset+Math.round(48000*time))));
    const db=time=>20*Math.log10(obs(A,loud,time)/obs(B,long,time));
    assert.ok(Math.abs(db(0))<.06 && db(.1)>1 && db(.2)>1, [db(0),db(.1),db(.2)].join(","));
    assert.deepEqual((await checkRender("short.wav",loud)).out,A.out);
    const dry=page.locator("#generated-dry-audio"), wet=page.locator("#generated-synth-audio");
    await dry.evaluate(el=>el.play());
    await page.waitForFunction(()=>document.getElementById("generated-dry-audio").currentTime>.04);
    await wet.evaluate(el=>el.play());
    await page.waitForFunction(()=>document.getElementById("generated-synth-audio").currentTime>.04);
    assert.ok(await dry.evaluate(el=>el.paused));
    // Run two different histories through the Studio's stereo audition.
    // Compare each channel to a fresh invocation of the downloaded mono C99.
    const stereo=Buffer.alloc(44+loud.pcm.length*2);
    loud.bytes.copy(stereo,0,0,36);
    stereo.write("data",36);
    stereo.writeUInt32LE(stereo.length-8,4);
    stereo.writeUInt16LE(2,22);
    stereo.writeUInt32LE(192000,28);
    stereo.writeUInt16LE(4,32);
    stereo.writeUInt32LE(stereo.length-44,40);
    const right=long.pcm.subarray(0,loud.pcm.length);
    const a=execFileSync(program,{input:loud.pcm}), b=execFileSync(program,{input:right});
    for(let i=0;i<loud.pcm.length;i+=2){
      stereo.writeInt16LE(loud.pcm.readInt16LE(i),44+2*i);
      stereo.writeInt16LE(right.readInt16LE(i),46+2*i);
    }
    await choose("stereo.wav",stereo);
    await status(/Ready · stereo/);
    const stereoOut=await downloadWet();
    assert.equal(stereoOut.length,stereo.length);
    assert.deepEqual(stereoOut.subarray(0,44),stereo.subarray(0,44));
    assert.deepEqual((await getBlob("#generated-dry-wav")).bytes,stereo);
    const stereoRecord=await record();
    assert.equal(stereoRecord.channels,2);
    assert.equal(stereoRecord.audio_processing,"dual_mono");
    assert.equal(stereoRecord.duration_s,loud.pcm.length/96000);
    assert.equal(stereoRecord.dry_wav_sha256,sha(stereo));
    assert.equal(stereoRecord.wav_sha256,sha(stereoOut));
    assert.match(await page.locator("#generated-audio-scope").textContent(),/independent left\/right processing/);
    assert.ok(await paused());
    let stereoError=0;
    for(let i=0;i<a.length;i+=2)
      stereoError=Math.max(stereoError,Math.abs(stereoOut.readInt16LE(44+2*i)-a.readInt16LE(i)),
        Math.abs(stereoOut.readInt16LE(46+2*i)-b.readInt16LE(i)));
    assert.ok(stereoError<=1,`Stereo/C mismatch: ${stereoError} LSB`);
    const bad=Buffer.from(loud.bytes);bad.writeUInt16LE(2,22);
    await choose("invalid.wav",bad);
    await status(/previous audio pair/);
    assert.deepEqual(await downloadWet(),stereoOut);
    await restore();
    await status(/Test signal restored/);
    assert.deepEqual(await downloadWet(),demo);
    assert.deepEqual((await getBlob("#generated-dry-wav")).bytes,demoDry);
    assert.deepEqual(await record(),demoRecord);
    assert.deepEqual((await checkRender("long.wav",long)).out,B.out);

    // A read interrupted by selecting a later WAV must never take over.
    // A hash interrupted by restoring the demo must never take over either.
    await page.evaluate(size=>{
      const read=File.prototype.arrayBuffer,subtle=crypto.subtle,digest=subtle.digest.bind(subtle);
      File.prototype.arrayBuffer=function(){
        if(!this.name.startsWith("held-"))return read.call(this);
        return new Promise(resolve=>{window.finishRead=()=>read.call(this).then(resolve);});
      };
      subtle.digest=(name,bytes)=>{
        if(!window.holdDigest || bytes.byteLength!==size)return digest(name,bytes);
        window.holdDigest=false;
        return new Promise(resolve=>{window.finishDigest=()=>digest(name,bytes).then(resolve);});
      };
    },loud.bytes.length);
    await choose("held-short.wav",loud.bytes);
    await page.waitForFunction(()=>typeof window.finishRead==="function");
    await choose("later-long.wav",long.bytes);
    await status(/later-long/);
    await page.evaluate(()=>window.finishRead());
    assert.deepEqual(await downloadWet(),B.out);
    await page.evaluate(()=>{window.holdDigest=true;});
    await choose("hash-short.wav",loud.bytes);
    await page.waitForFunction(()=>typeof window.finishDigest==="function");
    await restore();
    await page.evaluate(()=>window.finishDigest());
    assert.deepEqual(await downloadWet(),demo);
    await status(/Test signal restored/);
    // Exercise rendering while disconnected as well, using the same Blob
    // already qualified above as an actual download.
    await context.setOffline(true);
    await choose("offline-short.wav",loud.bytes);
    await status(/offline-short/);
    assert.deepEqual(await downloadWet(),A.out);
    await context.setOffline(false);
    const offlineRequests=requests;
    assert.equal(offlineRequests,0);
    await choose("held-long.wav",long.bytes);
    await page.waitForFunction(()=>document.querySelector("#generated-input-status").textContent.includes("Processing"));
    const switched=Buffer.from(source.toString().replace("650k","1meg"));
    await upload("different-leveler.cir",switched);
    await page.locator("#generated-synth-summary").getByText(/1000\.0 ms/).waitFor();
    const newDemo=await downloadWet();
    await page.evaluate(()=>window.finishRead());
    assert.deepEqual(await downloadWet(),newDemo);
    assert.equal((await record()).source_sha256,sha(switched));
    assert.ok(await paused());

    // Pass the raw SPICE export from the native KiCad fixture to Studio.
    // It must use the leveler pipeline, without claiming native contact proof.
    const native=fs.readFileSync(path.join(path.dirname(fixture),"../kicad/two_reservoir_leveler-export.cir"));
    await upload("native-leveler.cir",native);
    await page.waitForFunction(()=>document.querySelector("#generated-synth-summary").textContent.includes("650.0 ms"));
    const nativeRecord=await record();
    assert.equal(nativeRecord.source_sha256,sha(native));
    assert.equal(nativeRecord.c_sha256,sha(code));
    assert.equal(nativeRecord.native_topology,undefined);
    assert.deepEqual(await downloadWet(),demo);
    assert.ok(await paused());
    const nativeBad=Buffer.from(native.toString().replace(".end",".tran 1u 10m\n.end"));
    await upload("native-bad.cir",nativeBad);
    await page.locator("#msg").getByText(/Unsupported two-reservoir leveler/).waitFor();
    assert.equal((await record()).source_sha256,sha(native));
    assert.deepEqual(await downloadWet(),demo);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({url,browser:browser.version(),lsb:Math.max(A.error,B.error),
      compared_frames:(loud.pcm.length+long.pcm.length)/2,
      stereo_frames:loud.pcm.length/2,stereo_lsb:stereoError,recovery_db:[db(0),db(.1),db(.2)],
      musician_wav_http_requests:offlineRequests,native_export_source_sha256:sha(native)},null,2));
  }finally{
    await browser.close();
    fs.rmSync(dir,{recursive:true,force:true});
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

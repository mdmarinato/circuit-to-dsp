/* Scope: Studio's local PCM16 Worker path and generated native C99. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const os=require("node:os");
const path=require("node:path");
const {execFileSync}=require("node:child_process");
const {createHash}=require("node:crypto");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
const [url,fixture]=process.argv.slice(2);
const endpoint=new URL(url);
assert.ok(["127.0.0.1","localhost","[::1]"].includes(endpoint.hostname));
const isSubmount=endpoint.pathname!=="/";
const base=fs.readFileSync(fixture,"utf8");
const source=Buffer.from(isSubmount?base.replace("4.7k","1meg").replace("2n N=1.8","10u N=1"):base);
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");

function fixtureWav(frames, sampleAt){
  const pcm=Buffer.alloc(2*frames);
  for(let i=0;i<frames;i++)pcm.writeInt16LE(sampleAt(i),i*2);
  const head=Buffer.alloc(54);
  head.write("RIFF",0);head.write("WAVEfmt ",8);head.write("JUNK",36);head.write("data",46);
  for(const [at,x] of [[4,46+pcm.length],[16,16],[24,48000],[28,96000],[40,1],[50,pcm.length]])
    head.writeUInt32LE(x,at);
  for(const [at,x] of [[20,1],[22,1],[32,2],[34,16]])head.writeUInt16LE(x,at);
  head[44]=37;
  return {pcm,bytes:Buffer.concat([head,pcm])};
}
const controls=[30000,-30000,30000,-30000,0,0,20000,20000,16000,16032,16000,16033,-32768,32767];
const limit=fixtureWav(1440000,i=>{
  if(i<controls.length)return controls[i];
  if(i===8191)return 30000; // interval spanning the first Worker yield
  if(i===8192)return -30000;
  if(i<720000)return 14350+i%17-8;
  const t=i/48000;
  return Math.round(32767*Math.max(-1,Math.min(1,.62*Math.sin(2*Math.PI*997*t)+.41*Math.sin(2*Math.PI*7901*t))));
});
const short=fixtureWav(24000,i=>i===0?-32768:i===1?32767:Math.round(18000*Math.sin(2*Math.PI*785*i/48000)));

(async()=>{
  const browser=await launchFactoryBrowser(), dir=fs.mkdtempSync(path.join(os.tmpdir(),"c2d-drive-wav-"));
  try{
    const ctx=await browser.newContext({acceptDownloads:true}), page=await ctx.newPage();
    page.setDefaultTimeout(12000);
    await page.addInitScript(()=>{
      const WorkerNative=window.Worker;
      window.driveTrace={ready:0,progress:0,canceled:0,ticks:[]};
      window.Worker=class extends WorkerNative {
        constructor(...args){
          super(...args);
          this.addEventListener("message",({data})=>{
            if(data.type==="ready")window.driveTrace.ready++;
            if(data.type==="progress")window.driveTrace.progress++;
          });
        }
        postMessage(data,...rest){
          if(data.type==="cancel")window.driveTrace.canceled++;
          if(data.type==="render" && window.failDriveWorker){
            window.failDriveWorker=false;
            setTimeout(()=>this.onerror(new Event("error")),0);
            return;
          }
          return super.postMessage(data,...rest);
        }
      };
    });
    await page.goto(endpoint.href);
    const file=page.locator("#file"), wavInput=page.locator("#generated-input-wav");
    const upload=(name,buffer)=>file.setInputFiles({name,mimeType:"text/plain",buffer});
    const choose=(name,w)=>wavInput.setInputFiles({name,mimeType:"audio/wav",buffer:w.bytes});
    const status=needle=>page.locator("#generated-input-status").getByText(needle).waitFor();
    const record=async()=>JSON.parse((await blob("#generated-synth-record")).toString());
    async function blob(selector){
      const data=await page.locator(selector).evaluate(async a=>{
        const ref=await(await fetch(a.href)).blob();
        return new Promise((resolve,reject)=>{
          const read=new FileReader();
          read.onload=()=>resolve(read.result.split(",")[1]);
          read.onerror=reject;
          read.readAsDataURL(ref);
        });
      });
      return Buffer.from(data,"base64");
    }
    async function download(selector){
      const e=page.waitForEvent("download");
      await page.locator(selector).click();
      const file=await e;
      return {name:file.suggestedFilename(),bytes:fs.readFileSync(await file.path())};
    }
    await upload("authored-drive.cir",source);
    await page.getByRole("heading",{name:"Generated diode drive"}).waitFor();
    await page.waitForFunction(()=>window.driveTrace.ready===1);
    const demo=await blob("#generated-synth-wav"), demoRecord=await record();
    assert.equal(demoRecord.source_sha256,sha(source));
    const c=(await download("#generated-synth-c")).bytes;
    assert.equal(demoRecord.c_sha256,sha(c));
    fs.writeFileSync(path.join(dir,"drive.c"),c);
    fs.writeFileSync(path.join(dir,"check.c"),`#include <stdio.h>
#include "drive.c"
int main(int argc, char **argv) {
  (void)argv;
  DriveState s={0};
  int lo,hi;
  while((lo=getchar())!=EOF && (hi=getchar())!=EOF) {
    const int u=lo+(hi<<8), x=u>=32768?u-65536:u;
    const double volts=x/32768.0;
    const double y=argc>1?drive_transfer(volts):drive_next(&s,volts);
    const int r=(int)floor(32768*y+.5);
    const unsigned pcm=(unsigned)(r<-32768?-32768:r>32767?32767:r);
    if(putchar(pcm&255)==EOF || putchar((pcm>>8)&255)==EOF)return 1;
  }
  return 0;
}`);
    const oracle=path.join(dir,"check");
    execFileSync(process.env.CC||"cc",["-std=c99","-O2","-Wall","-Wextra","-Werror","check.c","-lm","-o",oracle],{cwd:dir});
    function compare(input,wet){
      const reference=execFileSync(oracle,{input:input.pcm,maxBuffer:input.pcm.length+32});
      assert.equal(wet.length,44+reference.length);
      let maxLsb=0;
      for(let i=0;i<reference.length;i+=2)
        maxLsb=Math.max(maxLsb,Math.abs(reference.readInt16LE(i)-wet.readInt16LE(i+44)));
      assert.ok(maxLsb<=1,`C99/Worker difference: ${maxLsb} LSB`);
      return maxLsb;
    }

    const requests=[];
    page.on("request",req=>{if(/^https?:/.test(req.url()))requests.push(req.url());});
    await ctx.setOffline(true);
    await page.evaluate(()=>{
      window.driveStart=performance.now();
      window.probeTimer=setInterval(()=>window.driveTrace.ticks.push(performance.now()),50);
    });
    await choose("thirty seconds.wav",limit);
    await status(/Ready · thirty seconds/);
    const timing=await page.evaluate(()=>{
      clearInterval(window.probeTimer);
      const times=[window.driveStart,...window.driveTrace.ticks,performance.now()];
      return {durationMs:times.at(-1)-times[0],ticks:times.length-2,
        maxGapMs:Math.max(...times.slice(1).map((x,i)=>x-times[i]))};
    });
    assert.ok(timing.ticks>=5 && timing.maxGapMs<750,JSON.stringify(timing));
    assert.ok(await page.locator("#generated-wav-progress").isHidden());
    assert.ok(await page.locator("#generated-dry-audio, #generated-synth-audio")
      .evaluateAll(audio=>audio.every(el=>el.paused)));
    const wet=await blob("#generated-synth-wav");
    assert.deepEqual(await blob("#generated-dry-wav"),limit.bytes);
    const digest=await record();
    assert.equal(digest.scope,"static_antiparallel_shockley_local_wav");
    assert.equal(digest.processing,"first_order_adaa");
    assert.equal(digest.duration_s,30);
    assert.equal(digest.sample_rate_hz,48000);
    for(const [field,bytes] of [["source_sha256",source],["dry_wav_sha256",limit.bytes],
      ["wav_sha256",wet],["c_sha256",c]])assert.equal(digest[field],sha(bytes));
    const maxLsb=compare(limit,wet);
    assert.equal(wet.readInt16LE(46),0);
    assert.equal(wet.readInt16LE(44+2*8192),0);
    const raw=execFileSync(oracle,["raw"],{input:limit.pcm,maxBuffer:limit.pcm.length+32});
    assert.ok(Math.abs(raw.readInt16LE(2))>20,"raw transfer must fail the antipodal control");
    await ctx.setOffline(false);
    const saved=await download("#generated-synth-wav");
    assert.match(saved.name,/diode-drive-user-wet\.wav/);
    assert.deepEqual(saved.bytes,wet);
    const dryDownload=await download("#generated-dry-wav");
    assert.match(dryDownload.name,/diode-drive-user-dry\.wav/);
    assert.deepEqual(dryDownload.bytes,limit.bytes);
    await ctx.setOffline(true);

    // Start a real long job, wait for worker progress, and cancel with one
    // click. The finished candidate should never replace the old pair.
    const progress=page.locator("#generated-wav-progress");
    const cancel=page.getByRole("button",{name:"Cancel WAV processing"});
    await choose("cancel.wav",limit);
    await page.waitForFunction(()=>document.querySelector("#generated-wav-progress").value>0);
    await cancel.click();
    await status(/WAV processing canceled/);
    assert.ok(await progress.isHidden());
    assert.deepEqual(await blob("#generated-synth-wav"),wet);
    assert.equal(await page.evaluate(()=>window.driveTrace.canceled),1);
    await choose("replace.wav",limit);
    await page.waitForFunction(()=>document.querySelector("#generated-wav-progress").value>0);
    await choose("short.wav",short);
    await status(/Ready · short/);
    const second=await blob("#generated-synth-wav");
    const secondLsb=compare(short,second);
    assert.equal(await page.evaluate(()=>window.driveTrace.canceled),2);
    // A different right-channel history must survive a real worker transfer.
    const stereo=Buffer.alloc(44+short.pcm.length*2), right=Buffer.from(short.pcm);
    short.bytes.copy(stereo,0,0,36);
    stereo.write("data",36);
    stereo.writeUInt32LE(stereo.length-8,4);
    stereo.writeUInt16LE(2,22);
    stereo.writeUInt32LE(192000,28);
    stereo.writeUInt16LE(4,32);
    stereo.writeUInt32LE(stereo.length-44,40);
    for(let i=0;i<right.length;i+=2){
      const r=Math.round((i%31-15)*1700);
      right.writeInt16LE(r,i);
      stereo.writeInt16LE(short.pcm.readInt16LE(i),44+2*i);
      stereo.writeInt16LE(r,46+2*i);
    }
    await choose("stereo.wav",{bytes:stereo});
    await status(/Ready · stereo/);
    const stereoOut=await blob("#generated-synth-wav");
    assert.equal(stereoOut.length,stereo.length);
    assert.deepEqual(stereoOut.subarray(0,44),stereo.subarray(0,44));
    assert.deepEqual(await blob("#generated-dry-wav"),stereo);
    const stereoRecord=await record();
    assert.equal(stereoRecord.channels,2);
    assert.equal(stereoRecord.audio_processing,"dual_mono");
    assert.equal(stereoRecord.duration_s,right.length/96000);
    assert.equal(stereoRecord.sample_rate_hz,48000);
    assert.equal(stereoRecord.dry_wav_sha256,sha(stereo));
    assert.equal(stereoRecord.wav_sha256,sha(stereoOut));
    const reference=execFileSync(oracle,{input:right});
    let stereoMaxLsb=0;
    for(let i=0;i<reference.length;i+=2){
      assert.equal(stereoOut.readInt16LE(44+2*i),second.readInt16LE(44+i));
      stereoMaxLsb=Math.max(stereoMaxLsb,Math.abs(stereoOut.readInt16LE(46+2*i)-reference.readInt16LE(i)));
    }
    assert.ok(stereoMaxLsb<=1,`Stereo/C mismatch: ${stereoMaxLsb} LSB`);
    const invalid={bytes:Buffer.from(short.bytes)};
    invalid.bytes.writeUInt32LE(44100,24);
    await choose("invalid.wav",invalid);
    await status(/previous audio pair/);
    assert.deepEqual(await blob("#generated-synth-wav"),stereoOut);
    await choose("restore.wav",limit);
    await page.waitForFunction(()=>document.querySelector("#generated-wav-progress").value>0);
    await page.getByRole("button",{name:"Use test signal"}).click();
    await status(/Test signal restored/);
    assert.deepEqual(await blob("#generated-synth-wav"),demo);
    assert.deepEqual(await record(),demoRecord);
    assert.equal(await page.evaluate(()=>window.driveTrace.ready),1);
    assert.deepEqual(requests,[]);
    await ctx.setOffline(false);

    // Force a worker fault at the message boundary, then prove the next
    // user action gets a new worker and the original demo survives.
    await page.evaluate(()=>{ window.failDriveWorker=true; });
    await choose("failed.wav",short);
    await status(/processor is unavailable/);
    assert.deepEqual(await blob("#generated-synth-wav"),demo);
    await choose("retry.wav",short);
    await status(/Ready · retry/);
    assert.deepEqual(await blob("#generated-synth-wav"),second);
    assert.equal(await page.evaluate(()=>window.driveTrace.ready),2);

    await upload("invalid-circuit.cir",Buffer.from(source.toString().replace("Dlo 0 out","Dlo out 0")));
    await page.locator("#msg").getByText(/unsupported diode/i).waitFor();
    await page.locator("#generated-synth").waitFor();
    assert.deepEqual(await blob("#generated-synth-wav"),second);
    assert.equal(await page.evaluate(()=>window.driveTrace.canceled),3);

    await choose("old-circuit.wav",limit);
    await page.waitForFunction(()=>document.querySelector("#generated-wav-progress").value>0);
    const replacement=fs.readFileSync(path.join(path.dirname(fixture),"schmitt-oscillator.cir"));
    await upload("verified-replacement.cir",replacement);
    await page.locator('#import-status[data-state="synth"]').waitFor();
    assert.equal((await record()).source_sha256,sha(replacement));
    assert.ok(await page.locator("#generated-dry").isHidden());
    assert.equal(await page.evaluate(()=>window.driveTrace.canceled),4);
    console.log(JSON.stringify({mount:endpoint.pathname,browser:browser.version(),larger_model:isSubmount,
      frames:limit.pcm.length/2,stereo_frames:right.length/2,stereo_lsb:stereoMaxLsb,lsb:Math.max(maxLsb,secondLsb,stereoMaxLsb),raw_mutant_first_crossing:raw.readInt16LE(2),
      ...timing,offline_warmed:true,wav_requests_before_fault:0,verified_cancel_events:4},null,2));
  }finally{
    await browser.close();
    fs.rmSync(dir,{recursive:true,force:true});
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

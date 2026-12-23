/**
 * Local browser qualification for the generated Schmitt oscillator upload.
 * Default: exercise both live output and OfflineAudioContext. For hosts
 * without a usable audio destination: C2DSP_SCHMITT_MODE=offline.
 * Select Firefox with C2DSP_BROWSER=firefox and the Playwright Firefox runtime.
 * Run from the Circuit2DSP checkout after npm ci, with the Python app already started:
 * CHROMIUM_PATH=/.../chrome-headless-shell node /path/to/this.cjs \
 *   http://127.0.0.1:34790/studio /path/to/original-schmitt-oscillator.cir
 */
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");

const [url, source] = process.argv.slice(2);
assert.ok(url && source, "Pass the local Studio URL and original Schmitt .cir path");
assert.ok(["127.0.0.1", "localhost", "[::1]"].includes(new URL(url).hostname), "Loopback Studio only");
const mode = process.env.C2DSP_SCHMITT_MODE ?? "live+offline";
assert.ok(["live+offline", "offline"].includes(mode),
  "C2DSP_SCHMITT_MODE must be live+offline or offline");
const offlineOnly = mode === "offline";
const { launchFactoryBrowser } = require("./factory_browser.cjs");
const hash = bytes => createHash("sha256").update(bytes).digest("hex");

function checkWav(bytes) {
  assert.equal(bytes.toString("ascii", 0, 4), "RIFF");
  assert.equal(bytes.toString("ascii", 8, 12), "WAVE");
  assert.equal(bytes.readUInt32LE(4) + 8, bytes.length);
  let format, pcm;
  for (let pos = 12; pos + 8 <= bytes.length; ) {
    const id = bytes.toString("ascii", pos, pos + 4);
    const size = bytes.readUInt32LE(pos + 4);
    const end = pos + 8 + size;
    assert.ok(end <= bytes.length, "WAV chunk is not truncated");
    if (id === "fmt ") {
      assert.ok(size >= 16);
      format = {
        encoding: bytes.readUInt16LE(pos + 8), channels: bytes.readUInt16LE(pos + 10),
        rate: bytes.readUInt32LE(pos + 12), bits: bytes.readUInt16LE(pos + 22),
      };
    }
    if (id === "data") pcm = bytes.subarray(pos + 8, end);
    pos = end + size % 2;
  }
  assert.deepEqual(format, { encoding: 1, channels: 1, rate: 48000, bits: 16 });
  assert.ok(pcm);
  assert.equal(pcm.length, format.rate * 2 * 2, "exactly two seconds of mono PCM16");
  let peak = 0, power = 0;
  for (let i = 0; i < pcm.length; i += 2) {
    const sample = pcm.readInt16LE(i) / 32768;
    peak = Math.max(peak, Math.abs(sample));
    power += sample * sample;
  }
  const rms = Math.sqrt(power / (pcm.length / 2));
  assert.ok(rms > .01 && peak < .99, "non-silent unclipped waveform");
  return { ...format, seconds: pcm.length / (2 * format.rate), peak, rms };
}

(async () => {
  const original = fs.readFileSync(source);
  const text = original.toString("utf8");
  const switchLine = /^S1\s+square\s+0\s+ramp\s+0\s+SCH\s+OFF\s*$/mi;
  assert.match(text, switchLine, "exact original Schmitt feedback line");
  const changed = Buffer.from(text.replace(switchLine, "S1 square 0 square 0 SCH OFF"), "utf8");
  assert.notDeepEqual(changed, original);
  const browser = await launchFactoryBrowser();
  try {
    const page = await browser.newPage({ acceptDownloads: true });
    page.setDefaultTimeout(12000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.addInitScript(offlineOnly=>{
      if(offlineOnly){
        // Offline qualification must never accidentally pass via a live destination.
        window.offlineLiveAttempts=[];
        for(const name of ["AudioContext","webkitAudioContext"]){
          if(typeof window[name]!=="function")continue;
          window[name]=new Proxy(window[name],{
            construct(){
              window.offlineLiveAttempts.push(name);
              throw Error("Live AudioContext is not permitted in offline qualification.");
            }
          });
        }
        HTMLMediaElement.prototype.play=function(){
          window.offlineLiveAttempts.push("media play()");
          return Promise.reject(Error("Media playback is not permitted in offline qualification."));
        };
        document.addEventListener("play",()=>window.offlineLiveAttempts.push("media play event"),true);
        return;
      }
      const create=AudioContext.prototype.createGain;
      const resume=AudioContext.prototype.resume;
      AudioContext.prototype.resume=function(){
        if(!window.delayNextKeysResume)return resume.call(this);
        window.delayNextKeysResume=false;
        return new Promise(resolve=>{
          window.finishKeysResume=()=>resolve(resume.call(this));
        });
      };
      AudioContext.prototype.createGain=function(){
        const gain=create.call(this);
        const meter=this.createAnalyser();
        meter.fftSize=1024;
        gain.connect(meter);
        window.keysMeter=meter;
        return gain;
      };
      window.keyEnergy=()=>{
        const meter=window.keysMeter;
        if(!meter)return 0;
        const frames=new Float32Array(meter.fftSize);
        meter.getFloatTimeDomainData(frames);
        return frames.reduce((sum,x)=>sum+x*x,0)/frames.length;
      };
    },offlineOnly);
    let payload;
    page.on("response",async response=>{
      if(response.ok() && response.url().endsWith("/circuit-graph"))payload=await response.json();
    });
    await page.goto(url);
    const controls = {
      input: page.locator("#file"), panel: page.locator("#generated-synth"),
      audio: page.locator("#generated-synth-audio"), wav: page.locator("#generated-synth-wav"),
      c: page.locator("#generated-synth-c"), status: page.locator("#msg"),
    };
    await controls.input.setInputFiles({ name: path.basename(source), mimeType: "text/plain", buffer: original });
    await controls.panel.waitFor();
    await controls.audio.waitFor();
    await page.waitForFunction(() => {
      const audio = document.querySelector("#generated-synth-audio");
      return audio.readyState >= 1 && Number.isFinite(audio.duration);
    });
    assert.ok(Math.abs((await controls.audio.evaluate(audio => audio.duration)) - 2) < .001);

    assert.ok(await controls.audio.evaluate(audio=>audio.paused), "no autoplay");
    const keys=page.getByRole("group",{name:"Schmitt keyboard"});
    const c4=keys.getByRole("button",{name:"C4 (A)",exact:true});
    const d4=keys.getByRole("button",{name:"D4 (S)",exact:true});
    const pressed=name=>page.waitForFunction(name=>document.querySelector(
      '#generated-keys button[aria-label="'+name+'"]')?.getAttribute("aria-pressed")==="true",name);
    const silent=()=>page.waitForFunction(()=>window.keyEnergy()<1e-8 &&
      !document.querySelector("#generated-keys button[aria-pressed=true]"));
    if(!offlineOnly){
      await controls.audio.evaluate(audio=>audio.play());
      await page.waitForFunction(()=>document.querySelector('#generated-synth-audio').currentTime>.05);

      await keys.focus();
      await page.keyboard.down("a");
      await pressed("C4 (A)");
      await page.waitForFunction(()=>window.keyEnergy()>.001);
      assert.ok(await controls.audio.evaluate(audio=>audio.paused));
      await page.keyboard.down("s");
      await pressed("D4 (S)");
      assert.equal(await c4.getAttribute("aria-pressed"),"false");
      await page.keyboard.up("s");
      await pressed("C4 (A)");
      await page.keyboard.down("Control");
      await page.keyboard.up("a");
      await page.keyboard.up("Control");
      await silent();
      await d4.click();
      await pressed("D4 (S)");
      await silent();

      await keys.focus();
      await page.evaluate(()=>{window.delayNextKeysResume=true;});
      await page.keyboard.down("a");
      await page.waitForFunction(()=>typeof window.finishKeysResume==="function");
      await page.keyboard.up("a");
      await page.evaluate(()=>window.finishKeysResume());
      await silent();
      await page.keyboard.down("a");
      await pressed("C4 (A)");
      await page.keyboard.press("Escape");
      await page.keyboard.up("a");
      await silent();
    }

    // Offline rendering measures real PeriodicWave output, not HTML state.
    const spectrum=await page.evaluate(async ({encoded,offlineOnly})=>{
      const bytes=Uint8Array.from(atob(encoded),x=>x.charCodeAt(0));
      const partials=schmittKeys.readPartials(bytes);
      const values=[];
      for(const sr of [44100,48000,96000]) for(const [midi,f] of [[57,220],[69,440],[93,1760]]) {
        const warmup=offlineOnly ? sr/4 : 0;
        const ctx=new OfflineAudioContext(1,sr+warmup,sr);
        const arr=schmittKeys.waveArrays(partials,midi,sr);
        const osc=ctx.createOscillator();
        osc.setPeriodicWave(ctx.createPeriodicWave(arr.real,arr.imag,{disableNormalization:true}));
        osc.frequency.value=f; osc.connect(ctx.destination); osc.start();
        const samples=(await ctx.startRendering()).getChannelData(0);
        function measure(wave, diagnostic=false){
          let peak=0, energy=0, mean=0;
          for(const x of wave){peak=Math.max(peak,Math.abs(x));energy+=x*x/sr;mean+=x/sr;}
          const magnitude=k=>{
            let a=0,b=0;
            for(let i=0;i<wave.length;i++){
              const p=2*Math.PI*k*f*i/sr;
              a+=wave[i]*Math.cos(p); b+=wave[i]*Math.sin(p);
            }
            return 2*Math.hypot(a,b)/sr;
          };
          let attributed=0, measuredFundamental, maxLowerError=0;
          for(let k=1;k<arr.real.length;k++){
            const gain=magnitude(k);
            attributed+=gain*gain/2;
            if(k===1)measuredFundamental=gain;
            if(k<=3)maxLowerError=Math.max(maxLowerError,Math.abs(gain-Math.hypot(arr.real[k],arr.imag[k])));
          }
          const nonHarmonicRatio=Math.max(0,(energy-attributed)/energy);
          const result={peak,mean,measuredFundamental,maxLowerError,nonHarmonicRatio};
          // Report whether residual energy aligns with omitted *integer*
          // harmonics; a warmup-resistant residual is not by itself proof of aliasing.
          if(diagnostic && nonHarmonicRatio>=.0001){
            let extra=0;
            for(let k=arr.real.length;k*f<sr/2;k++)extra+=magnitude(k)**2/2;
            result.omittedHarmonicRatio=extra/energy;
          }
          return result;
        }
        const first=measure(samples.subarray(0,sr),offlineOnly);
        values.push({sr,f,...first,...(offlineOnly ? {warmed:measure(samples.subarray(warmup),true)} : {})});
      }
      return values;
    },{encoded:payload.keyboard_fourier_f32le,offlineOnly});
    function spectralFailures(point) {
      const failures=[];
      if(!(point.peak<.601 && point.measuredFundamental>.1))failures.push("level/fundamental");
      if(!(Math.abs(point.mean)<1e-4))failures.push("DC");
      if(!(point.maxLowerError<.004))failures.push("low harmonics");
      if(!(point.nonHarmonicRatio<.0001))failures.push("residual energy");
      return failures;
    }
    const spectralErrors=[];
    for(const point of spectrum){
      for(const [window,measurement] of [["initial",point],["warmed",point.warmed]]){
        if(!measurement)continue;
        const failures=spectralFailures(measurement);
        if(failures.length)spectralErrors.push({window,sr:point.sr,f:point.f,failures});
      }
      if(!offlineOnly)assert.deepEqual(spectralErrors,[],JSON.stringify(point));
    }
    if(offlineOnly)console.log(JSON.stringify({mode,spectrum,spectralErrors},null,2));

    const download = async (control, suffix) => {
      const pending = page.waitForEvent("download");
      await control.click();
      const file = await pending;
      assert.ok(file.suggestedFilename().toLowerCase().endsWith(suffix), file.suggestedFilename());
      const downloadPath = await file.path();
      return { bytes: fs.readFileSync(downloadPath), downloadPath, filename: file.suggestedFilename() };
    };
    const wav = await download(controls.wav, ".wav");
    const wave = checkWav(wav.bytes);
    const c = await download(controls.c, ".c");
    const voice = await download(page.locator("#generated-voice-c"), ".c");
    assert.notDeepEqual(voice.bytes,c.bytes);
    const recordDownload = await download(page.locator("#generated-synth-record"), ".json");
    const record = JSON.parse(recordDownload.bytes.toString());
    assert.equal(record.source_sha256,hash(original));
    assert.equal(record.c_sha256,hash(c.bytes));
    assert.equal(record.wav_sha256,hash(wav.bytes));
    assert.equal(record.keyboard_sha256,hash(Buffer.from(payload.keyboard_fourier_f32le,"base64")));
    assert.ok(!("keyboard_fourier_f32le" in record));
    assert.ok(!("voice_c_source" in record));
    assert.equal(record.voice_c_sha256,hash(voice.bytes));
    assert.match(voice.bytes.toString(),new RegExp(record.keyboard_sha256));
    const dir=fs.mkdtempSync(path.join(os.tmpdir(),"c2d-voice-"));
    try {
      const fourier=path.join(dir,"partials.f32le");
      fs.writeFileSync(fourier,Buffer.from(payload.keyboard_fourier_f32le,"base64"));
      const native=JSON.parse(execFileSync(process.env.PYTHON || "python",
        ["scripts/check_schmitt_voice.py",voice.downloadPath,fourier],{encoding:"utf8"}));
      assert.equal(native.length,spectrum.length);
      for(const [i,point] of native.entries()) {
        assert.equal(point.hz,spectrum[i].f);
        assert.equal(point.rate,spectrum[i].sr);
        assert.ok(Math.abs(point.peak - .7*spectrum[i].peak)<.02);
      }
      console.log(JSON.stringify({native},null,2));
    } finally { fs.rmSync(dir,{recursive:true,force:true}); }
    const code = c.bytes.toString("ascii");
    assert.match(code, /\bschmitt_audio_init\s*\(/);
    assert.match(code, /\bschmitt_audio_next\s*\(/);
    execFileSync(process.env.CC || "cc",
      ["-std=c99", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", "-x", "c", c.downloadPath],
      { stdio: "pipe" });

    if(!offlineOnly){
      await keys.focus();
      await page.keyboard.down("a");
      await pressed("C4 (A)");
    }
    await controls.input.setInputFiles({ name: "changed-switch-control.cir", mimeType: "text/plain", buffer: changed });
    await page.waitForFunction(() =>
      /does not match|unsupported|(?:switch|schmitt|feedback).*(?:requires|expected|reject|invalid|unverified)/i
      .test(document.querySelector("#msg").textContent));
    await controls.panel.waitFor({ state: "hidden" });
    if(!offlineOnly){
      await page.keyboard.up("a");
      await silent();
    }
    assert.equal(await page.locator("#generated-voice-c").getAttribute("href"),null);
    assert.ok(await controls.audio.isHidden() && await controls.wav.isHidden() && await controls.c.isHidden());
    assert.ok(await controls.audio.evaluate(el => !el || el.paused),
      "the rejected upload must not leave the old generated audio playing");
    const rejection = await controls.status.textContent();
    assert.doesNotMatch(rejection, /(?:generating|analyzing|uploading)\b/i);

    // A fresh correct upload must work after rejecting the modified circuit.
    await controls.input.setInputFiles({ name: "original-again.cir", mimeType: "text/plain", buffer: original });
    await controls.panel.waitFor();
    const again = await download(controls.wav, ".wav");
    assert.deepEqual(again.bytes, wav.bytes);
    const pattern = "**/circuit-graph";
    await page.route(pattern,async route=>{
      const response=await route.fetch();
      const model=await response.json();
      model.voice_c_sha256="0".repeat(64);
      await route.fulfill({response,json:model});
    });
    await controls.input.setInputFiles({ name: "tampered-paired-result.cir", mimeType: "text/plain", buffer: original });
    await controls.status.getByText(/did not match their conversion record/i).waitFor();
    assert.ok(await controls.panel.isHidden());
    assert.deepEqual(errors, []);
    if(offlineOnly)assert.deepEqual(await page.evaluate(()=>window.offlineLiveAttempts),[]);
    console.log(JSON.stringify({
      browser: browser.version(), mode, live_output_tested:!offlineOnly, source_sha256: hash(original), wave,
      ...(offlineOnly ? {spectralErrors} : {spectrum}),
      wav_sha256: hash(wav.bytes), c_sha256: hash(c.bytes), rejection,
      stage_results: {
        upload_and_metadata: "passed", offline_spectrum: spectralErrors.length ? "failed" : "passed",
        artifact_download_and_provenance: "passed", c_compiler: "passed",
        rejection_and_fresh_upload: "passed", tampered_record: "rejected",
        live_output: offlineOnly ? "not run" : "passed",
      },
    }, null, 2));
    assert.deepEqual(spectralErrors,[],"Browser spectral qualification failed.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });

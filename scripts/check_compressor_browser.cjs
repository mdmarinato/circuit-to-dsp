/* Local Chromium coverage of the compressor's dry/wet Studio workflow. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {createHash}=require("node:crypto");
const {execFileSync}=require("node:child_process");
const {chromium}=require(process.env.PLAYWRIGHT_PACKAGE || "playwright");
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

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH || "/usr/bin/chromium",
    args:["--autoplay-policy=no-user-gesture-required"]});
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
    await upload("reversed-current.cir",Buffer.from(source.toString().replace("Bcharge 0 env","Bcharge env 0")));
    await page.locator("#msg").getByText(/unsupported compressor/i).waitFor();
    assert.ok(await page.locator("#generated-synth").isHidden());
    assert.ok(await dryAudio.evaluate(el=>el.paused&&!el.hasAttribute("src")));
    assert.ok(await wetAudio.evaluate(el=>el.paused&&!el.hasAttribute("src")));

    await page.route("**/circuit-graph",async route=>{
      const response=await route.fetch();
      const model=await response.json();
      model.dry_wav_sha256="0".repeat(64);
      await route.fulfill({response,json:model});
    });
    await upload("original-again.cir",source);
    await page.locator("#msg").getByText(/did not match their conversion record/i).waitFor();
    assert.ok(await page.locator("#generated-synth").isHidden());
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({browser:browser.version(),dry_rms:rms(dry),wet_rms:rms(wet),
      duration_s:record.duration_s, dry_sha256:sha(dry), wet_sha256:sha(wet)},null,2));
  }finally{
    await browser.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

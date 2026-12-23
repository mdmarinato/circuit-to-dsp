/* Upload an authored recording independently of the factory demo and keep the actual downloads. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {createHash} = require("node:crypto");
const {launchFactoryBrowser} = require("./factory_browser.cjs");
const [url,out] = process.argv.slice(2);
const address = new URL(url);
assert.equal(address.protocol,"http:");
assert.equal(address.hostname,"127.0.0.1");
const rate=48000, frames=96000, wav=Buffer.alloc(44+2*frames);
wav.write("RIFF"); wav.writeUInt32LE(wav.length-8,4); wav.write("WAVEfmt ",8);
wav.writeUInt32LE(16,16); wav.writeUInt16LE(1,20); wav.writeUInt16LE(1,22);
wav.writeUInt32LE(rate,24); wav.writeUInt32LE(rate*2,28);
wav.writeUInt16LE(2,32); wav.writeUInt16LE(16,34);
wav.write("data",36); wav.writeUInt32LE(frames*2,40);
for(let n=0;n<frames;n++){
  const t=n/rate, amp=t<.25 || (t>=.85 && t<1.2) ? .055 : .82;
  const voice=.8*Math.sin(2*Math.PI*196*t)+.2*Math.sin(2*Math.PI*392*t);
  wav.writeInt16LE(Math.round(32767*amp*voice),44+2*n);
}
const source=fs.readFileSync(path.join(__dirname,"../fixtures/factory/feedforward-compressor.cir"));
const sha=data=>createHash("sha256").update(data).digest("hex");
(async()=>{
  const browser=await launchFactoryBrowser();
  try {
    const page=await browser.newPage({acceptDownloads:true});
    page.setDefaultTimeout(12000);
    const requests=[];
    page.on("request",request=>{if(/^https?:/.test(request.url())) requests.push(request.url());});
    await page.goto(url,{waitUntil:"networkidle"});
    await page.locator("#file").setInputFiles({name:"feedforward-compressor.cir",mimeType:"text/plain",buffer:source});
    await page.getByRole("heading",{name:"Generated feed-forward compressor"}).waitFor();
    assert.ok(await page.locator("#generated-plugin-build").isHidden(),"Compressor must not advertise an unqualified plugin");
    const count=requests.length;
    await page.context().setOffline(true);
    await page.locator("#generated-input-wav").setInputFiles({name:"trial-take.wav",mimeType:"audio/wav",buffer:wav});
    await page.locator("#generated-input-status").getByText(/Ready/).waitFor();
    const downloads={};
    for(const [name,selector] of Object.entries({"dry.wav":"#generated-dry-wav","processed.wav":"#generated-synth-wav",
      "compressor.c":"#generated-synth-c","conversion.json":"#generated-synth-record"})){
      const pending=page.waitForEvent("download");
      await page.locator(selector).click();
      await (await pending).saveAs(path.join(out,name));
      downloads[name]=fs.readFileSync(path.join(out,name));
    }
    assert.equal(requests.length,count);
    assert.deepEqual(downloads["dry.wav"],wav);
    assert.notDeepEqual(downloads["processed.wav"],wav);
    const record=JSON.parse(downloads["conversion.json"]);
    assert.equal(record.source_sha256,sha(source)); assert.equal(record.dry_wav_sha256,sha(wav));
    assert.equal(record.wav_sha256,sha(downloads["processed.wav"])); assert.equal(record.c_sha256,sha(downloads["compressor.c"]));
    fs.writeFileSync(path.join(out,"compressor-evidence.json"),JSON.stringify({browser:browser.version(),frames,rate,
      source_sha256:sha(source),local_requests:requests.length-count},null,2)+"\n",{flag:"wx"});
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});

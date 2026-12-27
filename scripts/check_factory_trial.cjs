/* Upload an authored recording independently of the factory demo and keep the actual downloads. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {createHash} = require("node:crypto");
const {launchFactoryBrowser} = require("./factory_browser.cjs");
const [url,out,expectation,fixture] = process.argv.slice(2);
assert.ok(["optional","required"].includes(expectation));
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
const input=fixture||path.join(__dirname,"../fixtures/factory/feedforward-compressor.cir");
const source=fs.readFileSync(input);
const sourceIsXml=path.extname(input)===".xml";
const sha=data=>createHash("sha256").update(data).digest("hex");
(async()=>{
  const browser=await launchFactoryBrowser();
  try {
    const page=await browser.newPage({acceptDownloads:true});
    page.setDefaultTimeout(12000);
    const requests=[];
    page.on("request",request=>{if(/^https?:/.test(request.url())) requests.push(request.url());});
    await page.goto(url,{waitUntil:"networkidle"});
    await page.locator("#file").setInputFiles({name:path.basename(input),mimeType:sourceIsXml?"application/xml":"text/plain",buffer:source});
    await page.getByRole("heading",{name:"Generated feed-forward compressor"}).waitFor();
    const card=page.locator("#generated-plugin-build");
    const plugin=await card.isVisible();
    if(expectation==="required") assert.ok(plugin,"Missing compressor plugin handoff");
    let pluginSourceSha=null;
    if(plugin){
      await card.locator("summary").click();
      const link=page.locator("#generated-plugin-circuit");
      assert.match(await page.locator("#generated-plugin-command").textContent(),/--compressor\b/);
      const pending=page.waitForEvent("download");
      await link.click();
      await (await pending).saveAs(path.join(out,"compressor-plugin.cir"));
      pluginSourceSha=sha(fs.readFileSync(path.join(out,"compressor-plugin.cir")));
      assert.equal((await page.locator("#generated-plugin-source-sha").textContent()).trim(),pluginSourceSha);
    }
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
    if(sourceIsXml){
      assert.equal(record.source_format,"kicad_xml");
      assert.equal(record.source_evidence_scope,"exported_xml_only");
      assert.equal(record.translated_netlist_sha256,pluginSourceSha);
      assert.notEqual(pluginSourceSha,record.source_sha256);
    }
    assert.equal(record.wav_sha256,sha(downloads["processed.wav"])); assert.equal(record.c_sha256,sha(downloads["compressor.c"]));
    fs.writeFileSync(path.join(out,"compressor-evidence.json"),JSON.stringify({browser:browser.version(),frames,rate,
      source_sha256:sha(source),source_format:sourceIsXml?"kicad_xml":"cir",local_requests:requests.length-count,plugin_source_sha256:pluginSourceSha},null,2)+"\n",{flag:"wx"});
  } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});

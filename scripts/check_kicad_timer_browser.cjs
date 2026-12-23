/* Verify the KiCad timer branch through actual Studio downloads and playback. */
const assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const {execFileSync}=require("node:child_process");
const fs=require("node:fs");
const path=require("node:path");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
const [url, text, native, bad, unannotated]=process.argv.slice(2);
assert.ok(url&&text&&native&&bad&&unannotated,"Pass loopback URL and four fixture paths");
assert.ok(["127.0.0.1","localhost","[::1]"].includes(new URL(url).hostname),"loopback only");
const sha=x=>createHash("sha256").update(x).digest("hex");
(async()=>{
 const b=await launchFactoryBrowser();
 try{
  const p=await b.newPage({acceptDownloads:true});
  p.setDefaultTimeout(15000);
  const errors=[];
  p.on("pageerror",e=>errors.push(e.message));
  await p.goto(url);
  const panel=p.locator("#generated-synth"), audio=p.locator("#generated-synth-audio");
  const bridge=p.locator("#generated-bridge-netlist"), status=p.locator("#msg");
  const initial=await p.locator("#net").inputValue();
  assert.ok(initial.trim());
  async function upload(file){
   const req=p.waitForResponse(r=>r.url().endsWith("/circuit-graph")&&r.request().method()==="POST")
     .then(r=>r.status());
   const chooser=p.waitForEvent("filechooser");
   await p.locator("#convert-file").click();
   await (await chooser).setFiles(file);
   return await req;
  }
  async function download(control,suffix){
   const pending=p.waitForEvent("download");
   await control.click();
   const result=await pending;
   assert.match(result.suggestedFilename(),new RegExp(suffix+"$","i"));
   const local=await result.path();
   return {local,name:result.suggestedFilename(),bytes:fs.readFileSync(local)};
  }
  async function generated(file,wantsBridge){
   const response=await upload(file);
   assert.equal(response,200);
   await panel.waitFor();
   await p.waitForFunction(()=>document.querySelector("#generated-synth-audio").readyState>=1);
   assert.equal(await p.locator("#generated-synth-title").textContent(),"Generated two-timer oscillator");
   assert.match(await status.textContent(),/Two-timer topology recognized\./i);
   assert.equal(await p.locator("#net").inputValue(),initial);
   for(const selector of ["#generated-keys","#generated-voice-c","#generated-dry","#generated-compressor-source"])
    assert.ok(await p.locator(selector).isHidden(),selector);
   assert.equal(await audio.evaluate(x=>x.duration),2);
   const wav=await download(p.locator("#generated-synth-wav"),"\\.wav");
   const c=await download(p.locator("#generated-synth-c"),"\\.c");
   const rec=JSON.parse((await download(p.locator("#generated-synth-record"),"\\.json")).bytes);
   assert.equal(rec.source_sha256,sha(fs.readFileSync(file)));
   assert.equal(rec.wav_sha256,sha(wav.bytes));
   assert.equal(rec.c_sha256,sha(c.bytes));
   assert.equal(rec.kind,"generated_timer_pair");
   assert.ok(!("wav" in rec || "c_source" in rec || "translated_netlist" in rec));
   assert.ok(await audio.evaluate(x=>x.paused));
   if(!wantsBridge){
    assert.ok(await bridge.isHidden());
    assert.equal(await bridge.getAttribute("href"),null);
    return {rec,wav,c};
   }
   assert.equal(rec.source_format,"kicad_xml");
   assert.equal(rec.native_topology.source_sha256,rec.source_sha256);
   assert.equal(rec.native_pin_nets.U2["5"],rec.native_pin_nets.U2["1"]);
   assert.notEqual(rec.native_pin_nets.U2["5"],rec.native_pin_nets.U2["6"]);
   assert.ok(await bridge.isVisible());
   assert.match(await p.locator("#generated-audio-scope").textContent(),/Mapped 24 KiCad pin contacts/);
   const translated=await download(bridge,"\\.(?:cir|spice|net|netlist)");
   assert.equal(translated.name,"recognized-two-timer.cir");
   assert.equal(sha(translated.bytes),rec.translated_netlist_sha256);
   assert.notEqual(rec.source_sha256,rec.translated_netlist_sha256);
   assert.match(translated.bytes.toString(),/c2d_astable/i);
   assert.match(translated.bytes.toString(),/c2d_oneshot/i);
   return {rec,wav,c,translated};
  }
  async function noGeneration(file,expectedStatus){
   const controls=[bridge,p.locator("#generated-synth-c"),p.locator("#generated-synth-wav"),p.locator("#generated-synth-record")];
   const oldLinks=await Promise.all(controls.map(c=>c.getAttribute("href")));
   const oldAudio=await audio.getAttribute("src");
   const response=await upload(file);
   assert.equal(response,expectedStatus);
   await p.waitForFunction(()=>["failed","unsupported"].includes(document.querySelector("#import-status").dataset.state));
   await panel.waitFor();
   assert.equal(await p.locator("#net").inputValue(),initial);
   assert.equal(await audio.getAttribute("src"),oldAudio);
   assert.deepEqual(await Promise.all(controls.map(c=>c.getAttribute("href"))),oldLinks);
   const message=await status.textContent();
   assert.ok(message.trim());
   return {status:response,message};
  }
  const a=await generated(text,false);
  const n=await generated(native,true);
  assert.deepEqual([n.wav.name,n.c.name],["two-timer-preview.wav","two-timer-audio.c"]);
  assert.deepEqual(n.wav.bytes,a.wav.bytes);
  assert.deepEqual(n.c.bytes,a.c.bytes);
  execFileSync(process.env.CC||"cc",["-std=c99","-Wall","-Wextra","-Werror","-fsyntax-only","-x","c",n.c.local]);
  await audio.evaluate(x=>x.play());
  await p.waitForFunction(()=>document.querySelector("#generated-synth-audio").currentTime>.03);
  const rejected=await noGeneration(bad,422);
  // The first result proved the real link download; compare the fresh
  // object URL directly, without triggering browser multi-download quotas.
  assert.equal(await upload(native),200);
  await p.locator('#import-status[data-state="synth"]').waitFor();
  await bridge.waitFor();
  const fresh=await bridge.evaluate(async a=>Array.from(new Uint8Array(await (await fetch(a.href)).arrayBuffer())));
  assert.deepEqual(Buffer.from(fresh),n.translated.bytes);
  const plain=await noGeneration(unannotated,200);
  assert.ok(await p.locator("#import-native-topology").isVisible(),"unannotated KiCad yields inspection evidence only");
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({browser:b.version(),native_fixture:path.basename(native),
    raw_xml_sha256:n.rec.source_sha256,translated_sha256:n.rec.translated_netlist_sha256,
    translated_name:n.translated.name,shared_wav_sha256:sha(n.wav.bytes),shared_c_sha256:sha(n.c.bytes),
    rejected,plain},null,2));
 }finally{await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

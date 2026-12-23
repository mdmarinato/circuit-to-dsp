/* Qualify Studio's browser-only handoff to the pinned local plugin builder. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {createHash}=require("node:crypto");
const {launchFactoryBrowser}=require("./factory_browser.cjs");

const [base,out]=process.argv.slice(2);
assert.ok(base&&out,"Usage: node scripts/check_plugin_handoff.cjs <loopback-base-url> <new-output-directory>");
const origin=new URL(base);
assert.ok(origin.protocol==="http:"&&["127.0.0.1","localhost","[::1]"].includes(origin.hostname));
fs.mkdirSync(out);
const fixture=name=>fs.readFileSync(path.join(__dirname,"../fixtures/factory",name+".cir"));
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
const designs={
  schmitt:{source:fixture("schmitt-oscillator"),kind:"generated_schmitt",target:"schmitt.cir",
    flag:"--schmitt",cLink:"#generated-voice-c",cHash:"voice_c_sha256",scope:[/CLAP/i,/MIDI/i]},
  leveler:{source:fixture("two-reservoir-leveler"),kind:"generated_leveler",target:"two-reservoir-leveler.cir",
    flag:"--leveler",cLink:"#generated-synth-c",cHash:"c_sha256",scope:[/CLAP/i,/VST3/i,/48\s*kHz/i]},
};
const unsupported=fixture("feedforward-compressor");
const differentSchmitt=fixture("schmitt-off-center");
function sampleWav(){
  const bytes=Buffer.alloc(44+9600);
  bytes.write("RIFF",0);bytes.writeUInt32LE(bytes.length-8,4);
  bytes.write("WAVEfmt ",8);bytes.writeUInt32LE(16,16);
  bytes.writeUInt16LE(1,20);bytes.writeUInt16LE(1,22);
  bytes.writeUInt32LE(48000,24);bytes.writeUInt32LE(96000,28);
  bytes.writeUInt16LE(2,32);bytes.writeUInt16LE(16,34);
  bytes.write("data",36);bytes.writeUInt32LE(bytes.length-44,40);
  for(let i=0;i<4800;i++)bytes.writeInt16LE(i%20<10?-14000:14000,44+2*i);
  return bytes;
}

async function checkMount(browser,mount,dir){
  fs.mkdirSync(dir);
  const context=await browser.newContext({acceptDownloads:true});
  try{
    const page=await context.newPage();
    page.setDefaultTimeout(15000);
    const errors=[], requests=[];
    page.on("pageerror",error=>errors.push(error.message));
    page.on("request",request=>{if(/^https?:/.test(request.url()))requests.push(request.url());});
    await page.goto(new URL(mount,origin).href,{waitUntil:"networkidle"});
    await page.setViewportSize({width:375,height:850});
    const card=page.locator("#generated-plugin-build");
    const link=page.locator("#generated-plugin-circuit");
    const sourceHash=page.locator("#generated-plugin-source-sha");
    const cHash=page.locator("#generated-plugin-c-sha");
    const command=page.locator("#generated-plugin-command");
    const scope=page.locator("#generated-plugin-scope");
    const upload=(name,buffer)=>page.locator("#file").setInputFiles({name,buffer,mimeType:"text/plain"});
    const state=name=>page.locator("#import-status[data-state='"+name+"']").waitFor();
    async function blob(selector){
      return Buffer.from(await page.locator(selector).evaluate(async a=>
        Array.from(new Uint8Array(await (await fetch(a.href)).arrayBuffer()))));
    }
    const record=async()=>JSON.parse((await blob("#generated-synth-record")).toString("utf8"));
    async function checkDesign(key,download=true){
      const expected=designs[key], sourceSha=sha(expected.source);
      await card.waitFor();
      if(!(await card.evaluate(el=>el.open)))await card.locator("summary").press("Enter");
      await link.waitFor();
      const rec=await record();
      assert.equal(rec.kind,expected.kind);
      assert.equal(rec.source_sha256,sourceSha);
      assert.match((await sourceHash.textContent()).trim(),new RegExp(sourceSha));
      assert.match((await cHash.textContent()).trim(),new RegExp(rec[expected.cHash]));
      assert.equal(sha(await blob(expected.cLink)),rec[expected.cHash]);
      assert.ok(await card.evaluate(el=>el.scrollWidth<=el.clientWidth+1),"Plugin card overflow on narrow viewport.");
      const dpf=(await page.locator("#generated-plugin-dpf").textContent()).trim();
      assert.match(dpf,/^[a-f0-9]{40}$/);
      const cmd=(await command.textContent()).trim();
      assert.ok(cmd.includes("scripts/build_plugin.py "+expected.flag+" "));
      assert.ok(cmd.includes("--dpf /path/to/DPF --output build/plugins"));
      assert.ok(cmd.endsWith(expected.target));
      assert.doesNotMatch(cmd,/wanted-shell-expansion/);
      for(const phrase of expected.scope)assert.match(await scope.textContent(),phrase);
      const href=await link.getAttribute("href");
      assert.match(href,/^blob:/);
      assert.equal(await link.getAttribute("download"),expected.target);
      if(download){
        // Offline too: a local download must not depend on a network service.
        const before=requests.length;
        await context.setOffline(true);
        try{
          const pending=page.waitForEvent("download");
          await link.click();
          const file=await pending;
          assert.equal(file.suggestedFilename(),expected.target);
          await file.saveAs(path.join(dir,expected.target));
          assert.deepEqual(fs.readFileSync(path.join(dir,expected.target)),expected.source);
          assert.equal(requests.length,before,"A plugin-handoff download triggered an HTTP request.");
        }finally{await context.setOffline(false);}
      }else assert.deepEqual(await blob("#generated-plugin-circuit"),expected.source);
      return {file:expected.target,source_sha256:sourceSha,generated_c_sha256:rec[expected.cHash],dpf_revision:dpf,href};
    }
    assert.ok(await card.isHidden());
    await upload("wanted-shell-expansion-\u0060printf-indicator\u0060.cir",designs.schmitt.source);
    await state("synth");
    const schmitt=await checkDesign("schmitt");
    await upload("provided-leveler.cir",designs.leveler.source);
    await state("leveler");
    const leveler=await checkDesign("leveler");
    const wav=sampleWav();
    await page.locator("#generated-input-wav").setInputFiles({name:"my-tone.wav",buffer:wav,mimeType:"audio/wav"});
    await page.locator("#generated-input-status").getByText(/Ready/).waitFor();
    assert.deepEqual(await blob("#generated-dry-wav"),wav);
    const wet=await blob("#generated-synth-wav");
    const wavRecord=await record();
    assert.equal(wavRecord.scope,"two_reservoir_leveler_local_wav");
    assert.notDeepEqual(wet,wav);
    await checkDesign("leveler",false);

    // A server rejection must leave the current generated model and its WAV.
    const invalid=Buffer.from(designs.schmitt.source.toString().replace("S1 square","S1 ramp"));
    await upload("invalid-schmitt.cir",invalid);
    await state("failed");
    await checkDesign("leveler",false);
    assert.deepEqual(await blob("#generated-dry-wav"),wav);
    assert.deepEqual(await blob("#generated-synth-wav"),wet);
    assert.deepEqual(await record(),wavRecord);

    // Read a real response completely, then hold its delivery to Studio.
    // Abort cannot erase this already-read response.
    await page.evaluate(()=>{
      const native=window.fetch, releases=Object.create(null);
      window.handoffHeld=releases;
      window.fetch=async function(url,opts){
        const res=await native(url,opts);
        const name=opts?.body?.name;
        if(name!=="canceled-schmitt.cir" && name!=="delayed-old.cir")return res;
        const captured=await res.json();
        return {ok:res.ok,json:()=>new Promise(resolve=>{
          releases[name]=()=>resolve(captured);
        })};
      };
    });
    async function delayed(name){
      await upload(name,differentSchmitt);
      await page.waitForFunction(n=>typeof window.handoffHeld[n]==="function",name);
    }
    async function release(name){
      await page.evaluate(async n=>{
        window.handoffHeld[n]();
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      },name);
    }
    await delayed("canceled-schmitt.cir");
    await page.locator("#cancel-upload").click();
    await state("canceled");
    assert.equal(await page.evaluate(()=>document.activeElement?.id),"convert-file");
    await release("canceled-schmitt.cir");
    await checkDesign("leveler",false);
    assert.deepEqual(await blob("#generated-synth-wav"),wet);
    assert.deepEqual(await record(),wavRecord);

    await delayed("delayed-old.cir");
    await checkDesign("leveler",false);
    assert.deepEqual(await blob("#generated-synth-wav"),wet);
    const staleBlob=await link.getAttribute("href");
    await upload("generic-compressor.cir",unsupported);
    await state("compressor");
    await release("delayed-old.cir");
    assert.equal((await record()).kind,"generated_compressor");
    assert.ok(await card.isHidden());
    assert.equal(await link.getAttribute("href"),null);
    assert.equal(await page.evaluate(url=>fetch(url).then(()=>true,()=>false),staleBlob),false,
      "Old verified source Blob remained accessible after replacing the model.");
    assert.deepEqual(errors,[]);
    const {href:schmittHref,...savedSchmitt}=schmitt;
    const {href:levelerHref,...savedLeveler}=leveler;
    return {mount,downloads:[savedSchmitt,savedLeveler],network_requests_during_download:0,
      rejected_upload_kept_user_wav:true,cancel_kept_user_wav:true,stale_response_ignored:true,
      old_link_revoked:true,keyboard_and_narrow_viewport:true};
  }finally{await context.close();}
}

(async()=>{
  const browser=await launchFactoryBrowser();
  try{
    const checks=[];
    for(const [mount,name] of [["/","root"],["/circuit2vult/","prefixed"]])
      checks.push(await checkMount(browser,mount,path.join(out,name)));
    const log={browser:browser.version(),checks};
    fs.writeFileSync(path.join(out,"browser-evidence.json"),JSON.stringify(log,null,2)+"\n");
    console.log(JSON.stringify(log,null,2));
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

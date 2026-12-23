/* Exercise the actual local Studio port picker, imports, exports and races. */
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const {launchFactoryBrowser} = require("./factory_browser.cjs");
const [url,xmlPath,outDir] = process.argv.slice(2);
assert.ok(url && ["127.0.0.1","localhost","[::1]"].includes(new URL(url).hostname));
const canonical = fs.readFileSync(xmlPath);
const targets={in:"/AUDIO_IN",out:"/AUDIO_OUT",return:"/AGND"};
const aliased=Buffer.from(canonical.toString().replace('name="/IN"','name="/AUDIO_IN"')
  .replace('name="/OUT"','name="/AUDIO_OUT"').replace('name="/GND"','name="/AGND"'));
const headerName="x-kicad-ports", pattern="**/circuit-graph";
const binding={source_sha256:createHash("sha256").update(aliased).digest("hex"),...targets};
const newer=Buffer.from("R1 in out 3.3k\nC1 out 0 47n\n");
const imported=/r1 in out 10k/i, replacement=/r1 in out 3\.3k/i;
function deferred(){
  let finish;
  const promise=new Promise(resolve=>{finish=resolve;});
  return {promise,finish};
}

(async()=>{
 const browser=await launchFactoryBrowser();
 try{
  const page=await browser.newPage({acceptDownloads:true});
  page.setDefaultTimeout(12000);
  const errors=[],wire=[];
  page.on("pageerror",error=>errors.push(error.message));
  page.on("request",req=>{
    if(req.url().endsWith("/circuit-graph")&&req.method()==="POST"){
      const { [headerName]:header }=req.headers();
      wire.push({header});
    }
  });
  // Intentionally let a stale binding response reach the application. A
  // generation guard is independently needed if a transport cannot abort.
  await page.addInitScript(name=>{
    const nativeFetch=window.fetch;
    window.portUploads=[];
    window.fetch=(request,init)=>{
      if(String(request).endsWith("/circuit-graph")&&init?.body instanceof Blob)
        window.portUploads.push(init.body.arrayBuffer().then(bytes=>Array.from(new Uint8Array(bytes))));
      if(init?.headers&&new Headers(init.headers).has(name)){
        const {signal,...withoutSignal}=init;
        return nativeFetch(request,withoutSignal);
      }
      return nativeFetch(request,init);
    };
  },headerName);
  await page.goto(url);
  const editor=page.locator("#net"), state=page.locator("#import-status");
  const form=page.locator("#kicad-ports"), apply=page.locator("#apply-kicad-ports");
  const selectors=Object.keys(targets).map(role=>[role,page.locator("#kicad-"+role)]);
  const before=await editor.inputValue();
  async function upload(name,bytes){
    const chooser=page.waitForEvent("filechooser");
    await page.locator("#convert-file").click();
    await (await chooser).setFiles({name,mimeType:name.endsWith(".xml")?"application/xml":"text/plain",buffer:bytes});
  }
  async function recognized(regex){
    await page.locator("#import-status[data-state=recognized]").waitFor();
    assert.match(await editor.inputValue(),regex);
  }
  async function showAliases(before){
    await upload("noncanonical.xml",aliased);
    await page.locator("#import-status[data-state=port_binding]").waitFor();
    await form.waitFor();
    assert.ok(await page.locator("#import-native-topology").isVisible(),"native audit retained");
    assert.equal(await editor.inputValue(),before,"binding offer does not load the new graph");
    assert.equal(wire.at(-1).header,undefined,"the original request is unbound");
    assert.deepEqual(await lastUpload(),aliased);
    assert.ok(await apply.isDisabled(),"explicit blank roles cannot be submitted");
    for(const [role,select] of selectors){
      assert.equal(await select.inputValue(),"",role+" role is initially unset");
      const choices=await select.locator("option").evaluateAll(opts=>opts.map(option=>option.value));
      assert.ok(choices.includes(targets[role]),role+" owns exact case/slash option");
    }
  }
  async function setAliases(){
    const count=wire.length;
    for(const [role,select] of selectors)await select.selectOption(targets[role]);
    assert.equal(wire.length,count,"selecting values alone does not send a request");
    assert.ok(await apply.isEnabled());
  }
  const lastUpload=async()=>Buffer.from(await page.evaluate(()=>window.portUploads.at(-1)));
  async function download(selector){
    const pending=page.waitForEvent("download");
    await page.locator(selector).click();
    return fs.readFileSync(await (await pending).path());
  }
  async function exportVult(){
    await page.locator("#msg").getByText(/Ready to listen/).waitFor();
    return download("#download-vult");
  }
  async function assertConfirmed(request){
    assert.deepEqual(JSON.parse(decodeURIComponent(request.header)),binding);
    assert.deepEqual(await lastUpload(),aliased,"the confirm request sends the original exact XML bytes");
  }

  await showAliases(before);
  await setAliases();
  await apply.click();
  await recognized(imported);
  await form.waitFor({state:"hidden"});
  assert.equal(wire.length,2);
  await assertConfirmed(wire[1]);
  const bound=await exportVult();
  const graph=JSON.parse((await download("#save-graph")).toString());
  assert.deepEqual(graph.native_ports,{bindings:targets,source_sha256:binding.source_sha256});
  assert.match(await page.locator("#import-native-topology").textContent(),
    /Input \/AUDIO_IN · Output \/AUDIO_OUT · Return \/AGND/);

  let count=wire.length;
  await upload("canonical.xml",canonical);
  await recognized(imported);
  assert.equal(wire.length,count+1);
  assert.equal(wire.at(-1).header,undefined);
  assert.ok(await form.isHidden(),"canonical KiCad still imports immediately");
  assert.deepEqual(await exportVult(),bound);
  fs.writeFileSync(path.join(outDir,"bound.vult"),bound);
  fs.writeFileSync(path.join(outDir,"bindings.json"),JSON.stringify(graph.native_ports,null,2));

  // Ask again, but keep the actual server confirmation response in flight.
  const loaded=await editor.inputValue();
  await showAliases(loaded);
  await setAliases();
  const held=deferred(), release=deferred(), finished=deferred();
  const handle=async route=>{
    if(!route.request().headers()[headerName])return route.continue();
    try{
      const response=await route.fetch({postData:aliased});
      assert.equal(response.status(),200);
      held.finish();
      await release.promise;
      await route.fulfill({response});
    }finally{finished.finish();}
  };
  await page.route(pattern,handle);
  try{
    await apply.click();
    await Promise.race([held.promise,new Promise((_,reject)=>
      setTimeout(()=>reject(Error("Confirmation response did not reach interception")),10000).unref())]);
    await assertConfirmed(wire.at(-1));
    await upload("newer.cir",newer);
    await recognized(replacement);
  }finally{
    release.finish();
  }
  await finished.promise;
  await page.unroute(pattern,handle);
  // Give handlers for the late HTTP response a turn; state must remain newest.
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
  assert.match(await editor.inputValue(),replacement);
  assert.equal(await state.getAttribute("data-state"),"recognized");
  assert.ok(await form.isHidden());
  const active=await editor.inputValue();
  await showAliases(active);
  const countBeforeCancel=wire.length;
  await page.locator("#kicad-in").selectOption(targets.in);
  await page.locator("#kicad-out").selectOption(targets.in);
  await page.locator("#kicad-return").selectOption(targets.return);
  assert.ok(await apply.isDisabled(),"duplicate roles must remain disabled");
  await page.locator("#cancel-kicad-ports").click();
  assert.equal(wire.length,countBeforeCancel);
  assert.ok(await form.isHidden());
  assert.equal(await editor.inputValue(),active);
  // Rejected typed evidence is visible without replacing the active model.
  const prior=await download("#download-vult");
  const original=canonical.toString();
  assert.match(original,/<node ref="R1" pin="2"[^>]*\/>/);
  for(const [name,source,detail,next] of [
    ["missing-pin.xml",original.replace(/<node ref="R1" pin="2"[^>]*\/>/,""),/R1\.2/,/no wire was inferred/],
    ["invalid-value.xml",original.replace("<value>10k</value>","<value>10mH</value>"),/matching KiCad unit/,/schematic or BOM/],
  ]){
    assert.notEqual(source,original);
    await upload(name,Buffer.from(source));
    const unsupported=page.locator("#import-status[data-state=unsupported]");
    await unsupported.getByText(detail).waitFor();
    assert.match(await unsupported.textContent(),next);
    assert.equal(await editor.inputValue(),active,"blocked XML must not replace the active circuit");
  }
  assert.deepEqual(await download("#download-vult"),prior,"the prior Vult export survives both blocked uploads");
  // A native CAD file is recognized by its extension, not guessed from its
  // browser MIME. Neither picker nor drop sends these bytes to the server.
  const beforeCadRequests=wire.length;
  const beforeCadVult=await page.locator("#vult").textContent();
  const binary=Buffer.from([0,1,255,2,3]);
  const drop=async (name,type,bytes)=>page.evaluate(({name,type,bytes})=>{
    const transfer=new DataTransfer();
    transfer.items.add(new File([new Uint8Array(bytes)],name,{type}));
    document.body.dispatchEvent(new DragEvent("drop",{dataTransfer:transfer,bubbles:true,cancelable:true}));
  },{name,type,bytes:Array.from(bytes)});
  await upload("test-cad.dch",binary);
  await page.locator("#import-status[data-state=unsupported]").getByText(/DipTrace \.dch.*print the schematic to PDF/).waitFor();
  await drop("test-cad-upper.DCH","application/pdf",binary);
  await page.locator("#import-file").getByText(/test-cad-upper.DCH/).waitFor();
  assert.match(await state.textContent(),/DipTrace \.dch.*compatible SPICE/);
  await drop("test-cad-audio.dch","audio/wav",binary);
  await page.locator("#import-file").getByText(/test-cad-audio.dch/).waitFor();
  assert.match(await state.textContent(),/DipTrace \.dch.*compatible SPICE/);
  await drop("unknown.binary","application/octet-stream",binary);
  await page.locator("#import-file").getByText(/unknown.binary/).waitFor();
  assert.match(await state.textContent(),/Choose a PDF.*previous circuit remains active/);
  assert.equal(wire.length,beforeCadRequests);
  assert.equal(await editor.inputValue(),active);
  assert.equal(await page.locator("#vult").textContent(),beforeCadVult);
  assert.equal(await page.locator("#download-vult").isEnabled(),true);
  await drop("actual-vector.pdf","application/pdf",fs.readFileSync(path.join(__dirname,"../examples/vector_rc.pdf")));
  await page.locator("#import-status[data-state=recognized]").waitFor();
  assert.equal(wire.length,beforeCadRequests+1);
  assert.notEqual(await editor.inputValue(),active);
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({browser:browser.version(),requests:wire.length,
    confirmation_count:wire.filter(r=>r.header).length,binding,canonical_and_stale:"passed"},null,2));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

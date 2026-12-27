/* Real browser round-trip for KiCad SPICE exports and owned passive AC decks. */
const assert=require("node:assert/strict");
const {createHash}=require("node:crypto");
const fs=require("node:fs");
const path=require("node:path");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
const [url,inputDir,outDir]=process.argv.slice(2);
assert.ok(url&&inputDir&&outDir,"Pass loopback origin, directory of exact KiCad exports and output directory");
const origin=new URL(url);
assert.ok(["127.0.0.1","localhost","[::1]"].includes(origin.hostname),"loopback only");
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
const { ["C2DSP_BROWSER"]:engine="chromium" }=process.env;
const read=name=>fs.readFileSync(path.join(inputDir,name+".cir"));
const forbiddenDirective=()=>{
 const text=read("rc").toString();
 assert.match(text,/^\.end[ \t]*\r?$/mi);
 return Buffer.from(text.replace(/^\.end[ \t]*\r?$/mi,".ac dec 20 10 20000\n.end"));
};

async function smoke(browser,mount){
 const page=await browser.newPage({acceptDownloads:true});
 page.setDefaultTimeout(15000);
 const errors=[], conversions=[];
 page.on("request",r=>{if(r.method()==="POST"&&r.url().endsWith("/convert"))conversions.push(r.url());});
 page.on("pageerror",e=>errors.push(e.message));
 const results={browser:browser.version(),mount,accepted:[],rejected:[]};
 const destination=path.join(outDir,engine,mount==="/"?"root":"submount");
 fs.mkdirSync(destination,{recursive:true});
 try{
  await page.goto(new URL(mount,origin).href);
  const editor=page.locator("#net"), state=page.locator("#import-status"), status=page.locator("#msg");
  async function upload(name,buffer){
   const response=page.waitForResponse(r=>r.url().endsWith("/circuit-graph")&&r.request().method()==="POST");
   const chooser=page.waitForEvent("filechooser");
   await page.locator("#convert-file").click();
   await (await chooser).setFiles({name:name+".cir",mimeType:"text/plain",buffer});
   return (await response).status();
  }
  for(const name of ["rc","high_pass","series_rlc"]){
   const bytes=read(name);
   assert.equal(await upload(name,bytes),200,name);
   await page.locator("#import-status[data-state=recognized]").waitFor();
   await page.locator("#t1").click();
   const disclosure=page.locator("#graph-evidence");
   await disclosure.waitFor();
   if(!(await disclosure.evaluate(el=>el.open)))await disclosure.locator("summary").click();
   await page.locator("#graph-sources").waitFor();
   const provenance=await page.locator("#graph-sources").innerText();
   assert.match(provenance,/KiCad-style SPICE/i);
   assert.match(provenance,/\/IN/);
   if(name==="series_rlc")assert.match(provenance,/Net-_L1-Pad1_/);
   const graphDownload=page.waitForEvent("download");
   await page.locator("#save-graph").click();
   const graph=JSON.parse(fs.readFileSync(await (await graphDownload).path(),"utf8"));
   assert.equal(graph.native_spice.source_sha256,sha(bytes));
   assert.equal(graph.native_spice.format,"kicad_style_spice");
   assert.equal(graph.components[0].origin.line,2);
   const pending=page.waitForEvent("download");
   await page.locator("#export").click();
   const download=await pending;
   assert.match(download.suggestedFilename(),/\.vult$/i);
   const local=path.join(destination,name+".vult");
   await download.saveAs(local);
   const source=fs.readFileSync(local);
   assert.match(source.toString(),/fun filter_sample/);
   results.accepted.push({name,input_sha256:sha(bytes),vult_sha256:sha(source),provenance});
  }
  const beforeNegatives=conversions.length;
  const retained=await editor.inputValue();
  assert.match(retained,/^l\d+\s/m,"RLC deck is the prior active circuit");
  for(const [name,bytes] of [["sallen_key",read("sallen_key")],
    ["diode_ac_coupled",read("diode_ac_coupled")],["unsupported-ac",forbiddenDirective()]]){
   const response=await upload(name,bytes);
   assert.equal(response,422,name);
   await page.waitForFunction(()=>["failed","unsupported"].includes(document.querySelector("#import-status").dataset.state));
   const message=(await status.textContent()).trim();
   assert.ok(message,name);
   assert.equal(await state.getAttribute("data-state")==="recognized",false);
   assert.equal(await editor.inputValue(),retained,name+" must not replace the active circuit");
   results.rejected.push({name,status:response,message,input_sha256:sha(bytes)});
  }
  assert.equal(conversions.length,beforeNegatives,"negative imports must not attempt /convert");
  let baseline=null;
  for(const [name,sweep,key,points,stop,sourceLine] of [
   ["ac-linear",".ac lin 3 1e3 3e3","points",3,3000,2],
   ["ac-octave",".ac oct 2 1e3 4k","points_per_octave",2,4000,2],
   ["ac-source-middle",".ac lin 3 1e3 3e3","points",3,3000,3],
   ["ac-source-last",".ac lin 3 1e3 3e3","points",3,3000,4],
  ]){
   const rows=["R1 in out 1k","C1 out 0 100n"];
   rows.splice(sourceLine-2,0,"V1 in 0 AC 1");
   const bytes=Buffer.from(["Owned passive sweep",...rows,sweep,".end",""].join("\n"));
   assert.equal(await upload(name,bytes),200,name);
   await page.locator("#import-status[data-state=recognized]").waitFor();
   await page.locator("#t1").click();
   const disclosure=page.locator("#graph-evidence");
   await disclosure.waitFor();
   if(!(await disclosure.evaluate(el=>el.open)))await disclosure.locator("summary").click();
   const envelope=page.locator("#graph-envelope");
   await envelope.waitFor();
   const provenance=await envelope.innerText();
   assert.match(provenance,/AC sweep .* were not run/i);
   assert.ok(provenance.includes("V1 (line "+sourceLine+")"));
   const graphDownload=page.waitForEvent("download");
   await page.locator("#save-graph").click();
   const graph=JSON.parse(fs.readFileSync(await (await graphDownload).path(),"utf8"));
   assert.equal(graph.native_spice.source_sha256,sha(bytes));
   assert.equal(graph.native_spice.test_source.line,sourceLine);
   assert.deepEqual(graph.native_spice.ac_sweep,{line:5,[key]:points,start_hz:1000,stop_hz:stop});
   const pending=page.waitForEvent("download");
   await page.locator("#export").click();
   const source=fs.readFileSync(await (await pending).path());
   assert.match(source.toString(),/fun filter_sample/);
   if(baseline)assert.deepEqual(source,baseline,"Changing a non-executed sweep must not change DSP");
   baseline=source;
   results.accepted.push({name,input_sha256:sha(bytes),vult_sha256:sha(source),provenance});
  }
  assert.deepEqual(errors,[]);
  fs.writeFileSync(path.join(destination,"result.json"),JSON.stringify(results,null,2)+"\n");
  console.log(JSON.stringify(results,null,2));
 }finally{await page.close();}
}
(async()=>{
 const browser=await launchFactoryBrowser();
 try{
  for(const mount of ["/","/circuit2vult/"])await smoke(browser,mount);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

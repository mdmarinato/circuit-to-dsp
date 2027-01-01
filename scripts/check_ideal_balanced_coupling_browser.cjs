/* Mandatory actual-browser test: bounded local one-input ideal differential reference. */
const assert=require("node:assert/strict"),fs=require("node:fs");
const {createHash}=require("node:crypto");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
async function download(page,control){
 const pending=page.waitForEvent("download");await page.locator(control).click();
 const d=await pending;return {name:d.suggestedFilename(),bytes:fs.readFileSync(await d.path())};
}
async function check(browser,target,width){
 const page=await browser.newPage({viewport:{width,height:860},acceptDownloads:true});
 const errors=[],outbound=[];let ready=false;
 page.on("pageerror",e=>errors.push(String(e)));
 page.on("request",r=>{if(ready&&/^https?:/.test(r.url()))outbound.push(r.url());});
 await page.addInitScript(()=>{
  globalThis.AudioContext=class{constructor(){throw Error("Unexpected audio context");}};
  if(navigator.mediaDevices)navigator.mediaDevices.getUserMedia=()=>{throw Error("Unexpected capture");};
  const original=File.prototype.arrayBuffer;
  File.prototype.arrayBuffer=async function(){if(this.name==="slow.csv")await new Promise(r=>setTimeout(r,300));return original.call(this);};
 });
 try{
  await page.goto(target,{waitUntil:"load"});
  const enabled=id=>page.waitForFunction(id=>!document.getElementById(id).disabled,id);
  const disabled=async id=>assert.ok(await page.locator("#"+id).isDisabled());
  await enabled("balanced-load");
  const source=await download(page,'a[download][href="ideal-balanced-coupling-source.zip"]');
  assert.equal(source.name,"ideal-balanced-coupling-source.zip");
  assert.equal(createHash("sha256").update(source.bytes).digest("hex"),"a4251f9b59acaeda7073b5971a323ff648dabf356fa5f965c36b3be9e96ba963");
  ready=true;
  await disabled("balanced-render");await disabled("balanced-output-csv");await disabled("balanced-file-render");
  const fixture=await download(page,"#balanced-test-csv");
  assert.equal(fixture.name,"ideal-balanced-one-input-test.csv");assert.match(fixture.bytes.toString("ascii"),/^in1\n0\n/);
  await page.selectOption("#balanced-load","600");
  await page.click("#balanced-render");await enabled("balanced-output-csv");
  assert.match(await page.locator("#balanced-output").textContent(),/19200 samples per output; load 600 Ω/);
  const initial=await download(page,"#balanced-output-csv");
  const rows=initial.bytes.toString("ascii").trimEnd().split("\n");
  assert.equal(rows.shift(),"positive_V,negative_V");assert.equal(rows.length,19200);
  for(const row of rows){const [p,n]=row.split(",").map(Number);assert(Number.isFinite(p)&&p===-n);}
  const file=page.locator("#balanced-file");
  await file.setInputFiles({name:"fixture.csv",mimeType:"text/csv",buffer:fixture.bytes});
  await disabled("balanced-output-csv");await disabled("balanced-file-render");
  await page.check("#balanced-rate");await enabled("balanced-file-render");
  await page.click("#balanced-file-render");await enabled("balanced-output-csv");
  assert.deepEqual((await download(page,"#balanced-output-csv")).bytes,initial.bytes);
  await page.selectOption("#balanced-load","2000");await disabled("balanced-output-csv");
  await page.click("#balanced-render");await enabled("balanced-output-csv");
  assert.notDeepEqual((await download(page,"#balanced-output-csv")).bytes,initial.bytes);
  await page.selectOption("#balanced-load","");await disabled("balanced-render");await disabled("balanced-output-csv");
  await page.selectOption("#balanced-load","600");
  await file.setInputFiles({name:"bad.csv",mimeType:"text/csv",buffer:Buffer.from("in1\n.01\n")});
  await page.click("#balanced-file-render");
  await page.waitForFunction(()=>document.getElementById("balanced-output").textContent.includes("refused"));
  await disabled("balanced-output-csv");
  await file.setInputFiles({name:"slow.csv",mimeType:"text/csv",buffer:fixture.bytes});
  await page.click("#balanced-file-render");await page.selectOption("#balanced-load","10000");
  await page.waitForTimeout(400);await disabled("balanced-output-csv");
  await page.selectOption("#balanced-load","600");await page.click("#balanced-render");await enabled("balanced-output-csv");
  assert.deepEqual((await download(page,"#balanced-output-csv")).bytes,initial.bytes);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);assert.deepEqual(outbound,[]);
  console.log("Ideal differential local CSV, explicit load and stale file recovery:",target,width,"PASS");
 }finally{await page.close();}
}
(async()=>{const browser=await launchFactoryBrowser();try{
 for(const target of process.argv.slice(2))for(const width of [390,1000])await check(browser,target,width);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});

/* Actual browser test of the local-only four-input ideal signal reference. */
const assert=require("node:assert/strict"),fs=require("node:fs");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
const {createHash}=require("node:crypto");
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
  await enabled("blend-render");
  const source=await download(page,'a[download][href="ideal-loaded-blend-source.zip"]');
  assert.equal(source.name,"ideal-loaded-blend-source.zip");
  assert.equal(createHash("sha256").update(source.bytes).digest("hex"),"e50cd26d30f6b0db39652181d7c34b7309e41936ba86c5501a0ddb5aecb173fc");
  ready=true;
  await disabled("blend-output-csv");await disabled("blend-file-render");
  const fixture=await download(page,"#blend-test-csv");
  assert.equal(fixture.name,"ideal-blend-four-input-test.csv");assert.match(fixture.bytes.toString("ascii"),/^in1,in2,in3,in4\n/);
  await page.click("#blend-render");await enabled("blend-output-csv");
  assert.match(await page.locator("#blend-output").textContent(),/9600 samples per output; zero algorithmic latency/);
  const initial=await download(page,"#blend-output-csv");
  const rows=initial.bytes.toString("ascii").trimEnd().split("\n");assert.equal(rows.shift(),"out1,out2");assert.equal(rows.length,9600);
  const file=page.locator("#blend-file");
  await file.setInputFiles({name:"fixture.csv",mimeType:"text/csv",buffer:fixture.bytes});
  await disabled("blend-output-csv");await disabled("blend-file-render");
  await page.check("#blend-rate");await enabled("blend-file-render");
  await page.click("#blend-file-render");await enabled("blend-output-csv");
  assert.deepEqual((await download(page,"#blend-output-csv")).bytes,initial.bytes);
  await page.fill("#blend-f1","0");await disabled("blend-output-csv");
  await page.click("#blend-render");await enabled("blend-output-csv");
  assert.notDeepEqual((await download(page,"#blend-output-csv")).bytes,initial.bytes);
  await page.fill("#blend-f1","1.1");await disabled("blend-render");await disabled("blend-output-csv");
  await page.fill("#blend-f1","0.5");await enabled("blend-render");
  await file.setInputFiles({name:"bad.csv",mimeType:"text/csv",buffer:Buffer.from("in1,in2,in3,in4\n.11,0,0,0\n")});
  await page.click("#blend-file-render");
  await page.waitForFunction(()=>document.getElementById("blend-output").textContent.includes("refused"));
  await disabled("blend-output-csv");
  await file.setInputFiles({name:"slow.csv",mimeType:"text/csv",buffer:fixture.bytes});
  await page.click("#blend-file-render");
  await page.fill("#blend-f2","0.25");
  await page.waitForTimeout(400);await disabled("blend-output-csv");
  await page.fill("#blend-f2","0.5");await page.click("#blend-render");await enabled("blend-output-csv");
  assert.deepEqual((await download(page,"#blend-output-csv")).bytes,initial.bytes);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.deepEqual(errors,[]);assert.deepEqual(outbound,[]);
  console.log("Ideal loaded blend four-input reference: local CSV, invalid controls and stale file recovery:",target,width,"PASS");
 }finally{await page.close();}
}
(async()=>{const browser=await launchFactoryBrowser();try{
 for(const target of process.argv.slice(2))for(const width of [390,1000])await check(browser,target,width);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});

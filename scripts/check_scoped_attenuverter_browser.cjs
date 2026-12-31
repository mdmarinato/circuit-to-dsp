/* Actual Chromium validation of the separate local numerical reference. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {createHash}=require('node:crypto');
const {launchFactoryBrowser}=require('./factory_browser.cjs');
async function download(page,control){
 const p=page.waitForEvent('download');await page.locator(control).click();const d=await p;
 return {name:d.suggestedFilename(),bytes:fs.readFileSync(await d.path())};
}
async function check(browser,target,width){
 const page=await browser.newPage({viewport:{width,height:880},acceptDownloads:true});
 const errors=[],outbound=[];let ready=false;
 page.on('pageerror',err=>errors.push(String(err)));
 page.on('request',req=>{if(ready&&/^https?:/.test(req.url()))outbound.push(req.url());});
 await page.addInitScript(()=>{
   globalThis.AudioContext=class{constructor(){throw Error('Unexpected audio context');}};
   if(navigator.mediaDevices)navigator.mediaDevices.getUserMedia=()=>{throw Error('Unexpected capture');};
 });
 try{
   await page.goto(target,{waitUntil:'load'});
   const enabled=id=>page.waitForFunction(id=>!document.getElementById(id).disabled,id);
   const disabled=async id=>assert.ok(await page.locator('#'+id).isDisabled());
   await enabled('atten-render');
   const source=await download(page,'#atten-download');
   assert.equal(source.name,'scoped-attenuverter-sources.zip');
   assert.equal(createHash('sha256').update(source.bytes).digest('hex'),'0f06435386b2880e1865f6bfdbf314234209fac83fa25893edef4beabd3346f4');
   ready=true;
   await disabled('atten-output-csv');await disabled('atten-file-render');
   const fixture=await download(page,'#atten-test-csv');assert.equal(fixture.name,'attenuverter-two-input-test.csv');
   assert.match(fixture.bytes.toString('ascii'),/^in1,in2\n/);
   await page.click('#atten-render');await enabled('atten-output-csv');
   assert.match(await page.locator('#atten-render-status').textContent(),/9600 samples per output; latency 64 samples retained/);
   const first=await download(page,'#atten-output-csv');assert.equal(first.name,'attenuverter-12-111-1-9-numerical-output.csv');
   const rows=first.bytes.toString('ascii').trimEnd().split('\n');assert.equal(rows.shift(),'out1,out2');assert.equal(rows.length,9600);
   assert.ok(rows.every(row=>row.split(',').length===2&&row.split(',').every(v=>Number.isFinite(Number(v)))));
   const file=page.locator('#atten-file');
   await file.setInputFiles({name:'test.csv',mimeType:'text/csv',buffer:fixture.bytes});
   await disabled('atten-output-csv');await disabled('atten-file-render');
   await page.check('#atten-rate');await enabled('atten-file-render');
   await page.click('#atten-file-render');await enabled('atten-output-csv');
   assert.deepEqual((await download(page,'#atten-output-csv')).bytes,first.bytes);
   await page.selectOption('#atten-j1','0');await page.selectOption('#atten-j3','0');await page.selectOption('#atten-j2','0');
   await disabled('atten-output-csv');assert.match(await page.locator('#atten-js-evidence').textContent(),/Idle-only: no measured active gain or phase/);
   await page.click('#atten-file-render');await enabled('atten-output-csv');
   const idle=await download(page,'#atten-output-csv');
   assert.equal(idle.name,'attenuverter-12-000-1-9-numerical-output.csv');
   assert.ok(idle.bytes.toString('ascii').trimEnd().split('\n').slice(1).every(row=>row.split(',').every(v=>Number(v)===0)));
   await file.setInputFiles({name:'invalid.csv',mimeType:'text/csv',buffer:Buffer.from('in1,in2\n.11,0\n')});
   await disabled('atten-output-csv');await page.click('#atten-file-render');
   await page.waitForFunction(()=>document.getElementById('atten-render-status').textContent.includes('Local numerical reference refused'));
   await disabled('atten-output-csv');await page.uncheck('#atten-rate');await disabled('atten-file-render');
   await page.selectOption('#atten-j1','1');await page.selectOption('#atten-j3','1');await page.selectOption('#atten-j2','1');
   await page.click('#atten-render');await enabled('atten-output-csv');
   assert.deepEqual((await download(page,'#atten-output-csv')).bytes,first.bytes);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   assert.deepEqual(outbound,[]);assert.deepEqual(errors,[]);
   console.log('Attenuverter scoped numerical reference local CSV refusal/recovery:',target,width,'PASS');
 }finally{await page.close();}
}
(async()=>{const browser=await launchFactoryBrowser();try{
 for(const target of process.argv.slice(2))for(const width of [390,1000])await check(browser,target,width);
}finally{await browser.close();}})().catch(error=>{console.error(error);process.exitCode=1;});

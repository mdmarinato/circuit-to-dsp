/* Actual Chromium interaction gate for fixed six-observation reference. */
const assert=require('node:assert/strict'),fs=require('node:fs');
const {createHash}=require('node:crypto'),{launchFactoryBrowser}=require('./factory_browser.cjs');
const header='cvfront,cvbusbuffer,gatefront,gatebusbuffer,buscv,busgate';
async function download(page,control){
 const pending=page.waitForEvent('download');await page.locator(control).click();const d=await pending;
 return {name:d.suggestedFilename(),bytes:fs.readFileSync(await d.path())};
}
function rows(bytes){
 const lines=bytes.toString('ascii').trimEnd().split('\n');assert.equal(lines.shift(),header);assert.equal(lines.length,9600);
 const result=lines.map(line=>line.split(',').map(Number));
 assert.ok(result.every(r=>r.length===6&&r.every(Number.isFinite)));return result;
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
   await enabled('bus-render');
   const source=await download(page,'#bus-download');assert.equal(source.name,'scoped-bus-driver-sources.zip');
   assert.equal(createHash('sha256').update(source.bytes).digest('hex'),'239900d0ce0a3dd671d132d613ad12e99a59b922e889f724a7f1822e038de681');
   ready=true;
   await disabled('bus-output-csv');await disabled('bus-file-render');
   const fixture=await download(page,'#bus-test-csv');assert.equal(fixture.name,'bus-driver-two-input-test.csv');
   assert.match(fixture.bytes.toString('ascii'),/^in1,in2\n/);
   await page.click('#bus-render');await enabled('bus-output-csv');
   assert.match(await page.locator('#bus-render-status').textContent(),/9600 samples per observation; latency 64 samples retained/);
   const first=await download(page,'#bus-output-csv');assert.equal(first.name,'bus-driver-12-11-0-0-numerical-output.csv');
   assert.ok(rows(first.bytes).every(v=>v[4]===0&&v[5]===0));
   const file=page.locator('#bus-file');
   await file.setInputFiles({name:'test.csv',mimeType:'text/csv',buffer:fixture.bytes});
   await disabled('bus-output-csv');await disabled('bus-file-render');
   await page.check('#bus-rate');await enabled('bus-file-render');
   await page.click('#bus-file-render');await enabled('bus-output-csv');
   assert.deepEqual((await download(page,'#bus-output-csv')).bytes,first.bytes);
   await page.selectOption('#bus-switch','1');await disabled('bus-output-csv');
   await page.click('#bus-file-render');await enabled('bus-output-csv');
   const closed=await download(page,'#bus-output-csv');assert.equal(closed.name,'bus-driver-12-11-1-0-numerical-output.csv');
   const closedRows=rows(closed.bytes);assert.ok(closedRows.every(v=>v[4]===v[1]&&v[5]===v[3]));
   assert.ok(closedRows.some(v=>Math.abs(v[4])+Math.abs(v[5])>0));
   await page.selectOption('#bus-cv','0');await page.selectOption('#bus-gate','0');await disabled('bus-output-csv');
   assert.match(await page.locator('#bus-js-evidence').textContent(),/Idle-only: no measured active gain or phase/);
   await page.click('#bus-file-render');await enabled('bus-output-csv');
   assert.ok(rows((await download(page,'#bus-output-csv')).bytes).every(v=>v.every(z=>z===0)));
   await file.setInputFiles({name:'invalid.csv',mimeType:'text/csv',buffer:Buffer.from('in1,in2\n.11,0\n')});
   await disabled('bus-output-csv');await page.click('#bus-file-render');
   await page.waitForFunction(()=>document.getElementById('bus-render-status').textContent.includes('Local numerical reference refused'));
   await disabled('bus-output-csv');await page.uncheck('#bus-rate');await disabled('bus-file-render');
   await page.selectOption('#bus-cv','1');await page.selectOption('#bus-gate','1');await page.selectOption('#bus-switch','0');
   await page.click('#bus-render');await enabled('bus-output-csv');
   assert.deepEqual((await download(page,'#bus-output-csv')).bytes,first.bytes);
   assert.equal((await page.locator('#bus-results').textContent()).split('\n').length,6);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   assert.deepEqual(outbound,[]);assert.deepEqual(errors,[]);
   console.log('Bus Driver scoped numerical reference six-observation local CSV:',target,width,'PASS');
 }finally{await page.close();}
}
(async()=>{const browser=await launchFactoryBrowser();try{
 for(const target of process.argv.slice(2))for(const width of [390,1000])await check(browser,target,width);
}finally{await browser.close();}})().catch(error=>{console.error(error);process.exitCode=1;});

/* Actual Chromium checks of the fixed, local-only scoped numerical workflow. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {launchFactoryBrowser}=require('./factory_browser.cjs');
async function download(page,button){
  const pending=page.waitForEvent('download');
  await page.locator(button).click();
  const d=await pending;
  return {name:d.suggestedFilename(),bytes:fs.readFileSync(await d.path())};
}
async function check(browser,target,width){
  const page=await browser.newPage({viewport:{width,height:880},acceptDownloads:true});
  const errors=[],outbound=[];
  let ready=false;
  page.on('pageerror',err=>errors.push(String(err)));
  page.on('request',req=>{if(ready&&/^https?:/.test(req.url()))outbound.push(req.url());});
  await page.addInitScript(()=>{
    globalThis.AudioContext=class{constructor(){throw Error('Unexpected audio context');}};
    if(navigator.mediaDevices)navigator.mediaDevices.getUserMedia=()=>{throw Error('Unexpected capture');};
  });
  try{
    await page.goto(target,{waitUntil:'load'});
    await page.locator('#scoped-profile').waitFor();
    await page.waitForFunction(()=>!document.getElementById('scoped-profile').disabled);
    ready=true;
    const expectEnabled=id=>page.waitForFunction(id=>!document.getElementById(id).disabled,id);
    const expectDisabled=async id=>assert.ok(await page.locator('#'+id).isDisabled());
    assert.equal(await page.locator('#scoped-profile option').count(),6);
    assert.match(await page.locator('#scoped-evidence').textContent(),/12\/12 active, 12\/12 idle pass/);
    await expectDisabled('scoped-output-csv');
    await expectDisabled('scoped-render-file');
    const fixture=await download(page,'#scoped-test-csv');
    assert.equal(fixture.name,'adder-six-channel-test.csv');
    assert.match(fixture.bytes.toString('ascii'),/^in1,in2,in3,in4,in5,in6\n/);
    await page.click('#scoped-render');await expectEnabled('scoped-output-csv');
    assert.match(await page.locator('#scoped-render-status').textContent(),/9600 samples per output; latency 64 samples/);
    const first=await download(page,'#scoped-output-csv');
    assert.equal(first.name,'adder-12-470-5600-100000-numerical-output.csv');
    const lines=first.bytes.toString('ascii').trimEnd().split('\n');
    assert.equal(lines.shift(),'out1,out2');assert.equal(lines.length,9600);
    assert.ok(lines.every(l=>l.split(',').length===2&&l.split(',').every(v=>Number.isFinite(Number(v)))));
    const file=page.locator('#scoped-file');
    await file.setInputFiles({name:'test.csv',mimeType:'text/csv',buffer:fixture.bytes});
    await expectDisabled('scoped-output-csv');await expectDisabled('scoped-render-file');
    await page.check('#scoped-rate');await expectEnabled('scoped-render-file');
    await page.click('#scoped-render-file');await expectEnabled('scoped-output-csv');
    assert.deepEqual((await download(page,'#scoped-output-csv')).bytes,first.bytes);
    await page.selectOption('#scoped-profile','adder-15-47000-47000-6800');await expectDisabled('scoped-output-csv');
    await page.click('#scoped-render-file');await expectEnabled('scoped-output-csv');
    const changed=await download(page,'#scoped-output-csv');
    assert.equal(changed.name,'adder-15-47000-47000-6800-numerical-output.csv');
    assert.notDeepEqual(changed.bytes,first.bytes);
    await file.setInputFiles({name:'invalid.csv',mimeType:'text/csv',buffer:Buffer.from('in1,in2,in3,in4,in5,in6\n0,0,0,0,0,.11\n')});
    await expectDisabled('scoped-output-csv');
    await page.click('#scoped-render-file');
    await page.waitForFunction(()=>document.getElementById('scoped-render-status').textContent.includes('Local numerical reference refused'));
    await expectDisabled('scoped-output-csv');
    await page.uncheck('#scoped-rate');await expectDisabled('scoped-render-file');
    await page.click('#scoped-render');await expectEnabled('scoped-output-csv');
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(outbound,[]);assert.deepEqual(errors,[]);
    console.log('Scoped numerical reference, local CSV refusal/recovery:',target,width,'PASS');
  }finally{await page.close();}
}
(async()=>{
  const browser=await launchFactoryBrowser();
  try{
    for(const target of process.argv.slice(2))for(const width of [390,1000])await check(browser,target,width);
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

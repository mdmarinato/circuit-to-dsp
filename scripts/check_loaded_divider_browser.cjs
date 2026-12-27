/* Exercise Studio's fixed-divider builder against the exact local CLI output. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const {launchFactoryBrowser}=require('./factory_browser.cjs');
const [url]=process.argv.slice(2);
const mount=new URL(url);
assert.ok(['127.0.0.1','localhost','[::1]'].includes(mount.hostname));

function expected(dir,values,index){
  const out=path.join(dir,index+'.cir'), flags=['position-percent','source-ohms','track-ohms','load-ohms'];
  execFileSync(process.env.PYTHON||'python3',['scripts/generate_loaded_pot.py',
    ...flags.flatMap((flag,i)=>['--'+flag,values[i]]),'--out',out]);
  return fs.readFileSync(out);
}

(async()=>{
  const browser=await launchFactoryBrowser(), dir=fs.mkdtempSync(path.join(os.tmpdir(),'c2d-divider-'));
  try{
    const mobile=mount.pathname!=='/';
    const page=await browser.newPage({acceptDownloads:true,viewport:mobile?
      {width:360,height:740}:{width:1100,height:820}});
    page.setDefaultTimeout(12000);
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.goto(url);
    await page.locator('#file').setInputFiles('fixtures/factory/feedforward-compressor.cir');
    await page.getByRole('heading',{name:'Generated feed-forward compressor'}).waitFor();
    const oldBytes=await page.locator('#generated-dry-wav').getAttribute('href');
    const player=page.locator('#generated-dry-audio');
    // Leave genuine audio sounding during dialog preview and input errors.
    await player.evaluate(async el=>{el.loop=true;await el.play();});
    await page.waitForFunction(()=>document.getElementById('generated-dry-audio').currentTime>.015);

    let network=0;
    page.on('request',req=>{if(/^https?:/.test(req.url()))network++;});
    const library=page.getByRole('dialog',{name:'Circuit library'});
    const launcher=library.getByRole('button',{name:'Build fixed divider'});
    await page.locator('#pre').click();
    await launcher.click();
    const dialog=page.getByRole('dialog',{name:'Fixed loaded divider'});
    const position=dialog.getByLabel('Position from ground (%)');
    const fields=[position,dialog.getByLabel('Source resistance (Ω)'),
      dialog.getByLabel('Track resistance (Ω)'),dialog.getByLabel('Load resistance (Ω)')];
    const preview=dialog.getByRole('button',{name:'Preview netlist'});
    const download=dialog.getByRole('button',{name:'Download .cir'});
    const apply=dialog.getByRole('button',{name:'Open in Studio'});
    const status=dialog.getByRole('status');
    const netlist=dialog.getByRole('region',{name:'Fixed divider netlist'});
    assert.ok(await position.evaluate(el=>el===document.activeElement));
    assert.ok(await apply.isDisabled());
    await page.keyboard.press('Escape');
    assert.ok(await launcher.evaluate(el=>el===document.activeElement));
    await page.keyboard.press('Enter');
    await position.press('Enter');
    await status.getByText(/Preview ready/).waitFor();
    const quarter=Buffer.from(await netlist.textContent());
    const rows=bytes=>bytes.toString('ascii').split('\n').filter(line=>!line.startsWith('*'));
    assert.deepEqual(rows(quarter),rows(fs.readFileSync('fixtures/factory/loaded-pot-quarter.cir')));
    assert.deepEqual(quarter,expected(dir,['25','1000','100000','33000'],'default'));

    const pending=page.waitForEvent('download');
    await download.click();
    const file=await pending;
    assert.equal(file.suggestedFilename(),'fixed-loaded-divider.cir');
    assert.deepEqual(fs.readFileSync(await file.path()),quarter);
    await position.fill('0');
    assert.ok(await apply.isDisabled());
    assert.ok(await netlist.isHidden());
    await preview.click();
    await status.getByText(/wiper is ground/).waitFor();
    assert.ok(await apply.isDisabled() && await download.isDisabled());
    assert.equal(await position.getAttribute('aria-invalid'),'true');
    assert.ok(await position.evaluate(el=>el===document.activeElement));
    assert.equal(await player.evaluate(el=>el.paused),false);
    assert.equal(await page.locator('#generated-dry-wav').getAttribute('href'),oldBytes);
    assert.equal(network,0,'the unsaved draft must not contact the server');

    const set=async values=>{
      for(let i=0;i<fields.length;i++)await fields[i].fill(values[i]);
      await preview.click();
    };
    await set(['25','1e3','100000','33000']);
    await status.getByText(/plain decimal/).waitFor();
    assert.equal(await fields[1].getAttribute('aria-invalid'),'true');
    await set(['25','1000','2','33000']);
    await status.getByText(/track segment must be at least 1 ohm/).waitFor();
    const variants=[
      ['33.333333','1000.125','100000.000123','33000.1'],
      ['0.001','1','100000','10000000'],
      ['100.000000','1000','100000','33000']
    ];
    for(const [index,values] of variants.entries()){
      await set(values);
      await status.getByText(/Preview ready/).waitFor();
      assert.deepEqual(Buffer.from(await netlist.textContent()),expected(dir,values,index));
    }
    assert.doesNotMatch(await netlist.textContent(),/ top /);
    const fit=await dialog.evaluate(el=>[el.clientWidth,el.scrollWidth,
      el.getBoundingClientRect().x,window.innerWidth-el.getBoundingClientRect().right]);
    assert.ok(fit[1] <= fit[0]+1 && fit[2]>=-1 && fit[3]>=-1,JSON.stringify(fit));
    assert.equal(network,0);
    assert.equal(await player.evaluate(el=>el.paused),false);

    await apply.click();
    await dialog.waitFor({state:'hidden'});
    await library.waitFor({state:'hidden'});
    const loaded=page.locator('#import-status[data-state=recognized]');
    await loaded.waitFor();
    await loaded.getByText(/3 components/).waitFor();
    await page.locator('#vult').getByText(/process\(/).waitFor();
    assert.ok(await player.evaluate(el=>el.paused));
    assert.equal(await page.locator('#play').getAttribute('aria-pressed'),'false');
    assert.equal(await page.locator('#circuit-name').textContent(),'fixed-loaded-divider.cir');
    assert.ok(await page.locator('#pre').evaluate(el=>el===document.activeElement));

    await page.locator('#pre').click();
    await launcher.click();
    await set(['25','1000','100000','33000']);
    await apply.click();
    await loaded.getByText(/4 components/).waitFor();
    await page.locator('#vult').getByText(/process\(/).waitFor();
    assert.equal(await page.locator('#play').getAttribute('aria-pressed'),'false');
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({mount:mount.pathname,viewport:mobile?360:1100,
      browser:browser.version(),cliByteComparisons:4,previewNetworkRequests:0,
      invalidPreservedPlaying:true,openComponents:[3,4]},null,2));
  }finally{
    await browser.close();
    fs.rmSync(dir,{recursive:true,force:true});
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

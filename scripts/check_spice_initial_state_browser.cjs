/* Read-only intake regression: explicit stored voltage must not become zero state. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const {launchFactoryBrowser} = require('./factory_browser.cjs');

const [externalPath, ...targets] = process.argv.slice(2);
assert.ok(externalPath&&targets.length,'Supply a pinned external deck or --owned-only, and at least one Studio URL.');
const external = externalPath==='--owned-only'?null:fs.readFileSync(externalPath);
if(external)assert.equal(createHash('sha256').update(external).digest('hex'),
  '111f2a68e159f066b17e19e99f0cc1d94033263613a4a4a176274aa357dae85b');
const clean = 'R1 in out 10k\nC1 out 0 100n\n';
const charged = clean + '  .IC V(out)=5\n';

async function check(browser, target) {
  const page = await browser.newPage();
  page.setDefaultTimeout(10000);
  const conversions = [], errors = [];
  try {
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => {
      if (request.method() === 'POST' && new URL(request.url()).pathname.endsWith('/convert'))
        conversions.push(request.url());
    });
    await page.goto(target, {waitUntil:'networkidle'});
    const status = page.locator('#import-status');
    const circuit = () => page.evaluate(() => [
      document.querySelector('#current').textContent, document.querySelector('#net').value,
    ]);
    async function upload(name, bytes) {
      const chooser = page.waitForEvent('filechooser');
      await page.locator('#convert-file').click();
      await (await chooser).setFiles({
        name, mimeType:name.endsWith('.md')?'text/markdown':'text/plain', buffer:Buffer.from(bytes),
      });
    }
    await upload('clean.cir', clean + '* .ic is a comment\n');
    await page.locator('#import-status[data-state=recognized]').waitFor();
    const baseline = await circuit();
    const count = conversions.length;
    for (const [name, bytes] of [['charged.cir', charged],
                                 ['charged.md', '\x60\x60\x60spice\n' + charged + '\x60\x60\x60\n'],
                                 ['attached.cir', clean + '.ic,v(out)=5\n'],
                                 ['attached.md', '\x60\x60\x60spice\n' + clean + '.ic(v(out)=5)\n\x60\x60\x60\n'],
                                 ...(external?[['external.cir', external]]:[])]) {
      await upload(name, bytes);
      await page.locator('#import-status[data-state=failed],#import-status[data-state=unsupported]').waitFor();
      assert.match(await status.innerText(), /SPICE initial conditions \(\.ic\).*preserve the initial state/i);
      assert.deepEqual(await circuit(), baseline, name);
      assert.equal(conversions.length, count, name);
    }
    const conditional = clean + '.if,(0)\nR2 out 0 1k\n.endif,\n';
    for (const [name, bytes] of [['conditional.cir', conditional],
        ['conditional.md', '\x60\x60\x60spice\n' + conditional + '\x60\x60\x60\n']]) {
      await upload(name, bytes);
      await page.locator('#import-status[data-state=failed],#import-status[data-state=unsupported]').waitFor();
      assert.match(await status.innerText(), /SPICE conditional topology \(\.if\).*resolve the intended variant/i);
      assert.deepEqual(await circuit(), baseline, name);
      assert.equal(conversions.length, count, name);
    }
    const hierarchy = clean + '.subckt,unused in out\nR2 out 0 1k\n.ends,unused\n';
    for (const [name, bytes] of [['hierarchy.cir', hierarchy],
        ['hierarchy.md', '\x60\x60\x60spice\n' + hierarchy + '\x60\x60\x60\n']]) {
      await upload(name, bytes);
      await page.locator('#import-status[data-state=failed],#import-status[data-state=unsupported]').waitFor();
      assert.match(await status.innerText(), /SPICE hierarchy \(\.subckt\).*verified flat netlist/i);
      assert.deepEqual(await circuit(), baseline, name);
      assert.equal(conversions.length, count, name);
    }
    const thermal = 'R1 in out 10k\nD1 out 0 DSI\n.temp"80\n';
    for (const [name, bytes] of [['thermal.cir', thermal],
        ['thermal.md', '\x60\x60\x60spice\n' + thermal + '\x60\x60\x60\n']]) {
      await upload(name, bytes);
      await page.locator('#import-status[data-state=failed],#import-status[data-state=unsupported]').waitFor();
      assert.match(await status.innerText(), /SPICE operating temperature \(\.temp\).*preserve the specified temperature/i);
      assert.deepEqual(await circuit(), baseline, name);
      assert.equal(conversions.length, count, name);
    }
    const shunt = clean + '.options,notcshunt=1u\n';
    for (const [name, bytes] of [['shunt.cir', shunt],
        ['shunt.md', '\x60\x60\x60spice\n' + shunt + '\x60\x60\x60\n']]) {
      await upload(name, bytes);
      await page.locator('#import-status[data-state=failed],#import-status[data-state=unsupported]').waitFor();
      assert.match(await status.innerText(), /SPICE capacitance option \(cshunt\).*preserve the specified capacitance/i);
      assert.deepEqual(await circuit(), baseline, name);
      assert.equal(conversions.length, count, name);
    }
    const dependency=clean+'.inc, "not-loaded.lib"\n';
    const outside='\x60\x60\x60spice\n'+clean+'\x60\x60\x60\nR2 out 0 1k\n';
    const custom='R1 in out 10k\nD1 out 0 DSI\n.model, DSI D(IS=1e-5 N=1)\n';
    for(const [name,bytes,diagnostic] of [
      ['dependency.cir',dependency,/SPICE model file directive.*unsupported/i],
      ['outside.md',outside,/outside the netlist block on line 5/i],
      ['custom-model.cir',custom,/Custom diode model cards are unsupported/i],
    ]){
      await upload(name,bytes);
      await page.locator('#import-status[data-state=failed],#import-status[data-state=unsupported]').waitFor();
      const message=await status.innerText();
      assert.match(message,diagnostic);
      assert.ok(!message.includes('not-loaded.lib'));
      assert.deepEqual(await circuit(),baseline,name);
      assert.equal(conversions.length,count,name);
    }
    await upload('next.cir', clean.replace('10k', '12k'));
    await page.locator('#import-status[data-state=recognized]').waitFor();
    assert.notDeepEqual(await circuit(), baseline);
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({browser:browser.version(), target, refusals:15+Number(Boolean(external)),
      preservedCircuit:true, recovery:true}));
  } finally {
    await page.close();
  }
}

(async () => {
  const browser = await launchFactoryBrowser();
  try {
    for (const target of targets) await check(browser, target);
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode=1;});

/* Test the exact published CA-72 VCO library, without executing it. */
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {createHash} = require('node:crypto');
const {launchFactoryBrowser} = require('./factory_browser.cjs');

const [libraryPath, ...targets] = process.argv.slice(2);
const library = readFileSync(libraryPath);
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const expected = '8c36e3e42788fae4059f60a79d5e10fd48cf2b6625c7e5190571bb95383c3183';
assert.equal(sha(library), expected);
const positive = 'R1 in out 10k\nC1 out 0 100n\n';

(async () => {
  const browser = await launchFactoryBrowser();
  try {
    for (const target of targets) {
      assert.equal(new URL(target).hostname, '127.0.0.1');
      const page = await browser.newPage();
      page.setDefaultTimeout(9000);
      try {
        const errors = [], conversions = [];
        page.on('pageerror', error => errors.push(error.message));
        page.on('request', request => {
          if (request.method() === 'POST' && new URL(request.url()).pathname.endsWith('/convert'))
            conversions.push(request.url());
        });
        await page.goto(target, {waitUntil:'networkidle'});
        async function upload(name, mimeType, buffer) {
          const chooser = page.waitForEvent('filechooser');
          await page.locator('#convert-file').click();
          await (await chooser).setFiles({name, mimeType, buffer:Buffer.from(buffer)});
        }
        const active = () => page.evaluate(() => [
          document.querySelector('#current').textContent, document.querySelector('#net').value,
        ]);
        const status = page.locator('#import-status');
        await upload('control.cir', 'text/plain', positive);
        await page.locator('#import-status[data-state=recognized]').waitFor();
        const previous = await active(), count = conversions.length;
        const response = page.waitForResponse(r => r.request().method() === 'POST' &&
          new URL(r.url()).pathname.endsWith('/circuit-graph'));
        await upload('board1-vco.lib', 'application/octet-stream', library);
        const refusal = await response;
        assert.equal(sha(refusal.request().postDataBuffer()), expected);
        assert.equal(refusal.request().headers()['content-type'], 'text/plain');
        assert.equal(refusal.status(), 422);
        assert.match(await refusal.text(), /SPICE hierarchy \(\.subckt\) on line 37 is unsupported/);
        await page.locator('#import-status[data-state=failed], #import-status[data-state=unsupported]').waitFor();
        assert.match(await status.innerText(), /SPICE hierarchy \(\.subckt\) on line 37 is unsupported/);
        assert.deepEqual(await active(), previous);
        assert.equal(conversions.length, count);
        await upload('recovery.cir', 'text/plain', positive.replace('10k', '12k'));
        await page.locator('#import-status[data-state=recognized]').waitFor();
        assert.notDeepEqual(await active(), previous);
        assert.deepEqual(errors, []);
        console.log(JSON.stringify({mount:new URL(target).pathname,browser:browser.version(),
          original_sha256:expected,refusal:422,record:'.subckt',line:37,
          previous_circuit_preserved:true,converted_recovery:true}));
      } finally { await page.close(); }
    }
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });

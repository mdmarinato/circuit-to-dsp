/* A local Studio regression using authored marker/legacy KiCad XML inputs. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const {launchFactoryBrowser} = require('./factory_browser.cjs');
const [url, authored, legacy] = process.argv.slice(2);
assert.ok(url && ['127.0.0.1', 'localhost'].includes(new URL(url).hostname) && authored && legacy);

(async () => {
  const browser = await launchFactoryBrowser();
  try {
    const page = await browser.newPage({viewport:{width:360,height:850}});
    page.setDefaultTimeout(12000);
    const errors=[];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(url);
    const topology=page.locator('#import-native-topology');
    await page.locator('#file').setInputFiles(authored);
    await topology.getByText(/Explicit unloaded markers/).waitFor();
    const summary=await topology.textContent();
    assert.match(summary,/IN J1 pin 1 → \/VIN/);
    assert.match(summary,/OUT TP1 pin 1 → \/VOUT/);
    assert.match(summary,/does not include an attached cable, probe or load. No hardware measurement/);
    await page.locator('#current').getByText(require('node:path').basename(authored)).waitFor();
    const pendingDownload=page.waitForEvent('download');
    await page.getByRole('button',{name:'Download KiCad boundary evidence'}).click();
    const exported=JSON.parse(fs.readFileSync(await (await pendingDownload).path(), 'utf8'));
    assert.equal(exported.native_ports.source_sha256,createHash('sha256').update(fs.readFileSync(authored)).digest('hex'));
    assert.equal(exported.native_passive_boundaries.in.net,'/VIN');
    assert.equal(exported.native_passive_boundaries.out.assumption,'unloaded');
    const circuit=async () => page.evaluate(() => [
      document.querySelector('#current').textContent, document.querySelector('#net').value,
    ]);
    const original=await circuit();
    for (const corrupt of [
      body => { body.graph.native_ports.source_sha256='0'.repeat(64); },
      body => { body.native_topology.source_sha256='0'.repeat(64); },
      body => { body.graph.native_passive_boundaries.in.net='/WRONG'; },
    ]) {
      const modify=async route => {
        const response=await route.fetch(), body=await response.json();
        corrupt(body);
        await route.fulfill({response,json:body});
      };
      await page.route('**/circuit-graph',modify);
      await page.locator('#file').setInputFiles(authored);
      await page.locator('#msg').getByText(/boundary evidence did not match/).waitFor();
      assert.ok(await topology.isHidden());
      assert.ok(await page.locator('#save-graph').isHidden());
      assert.deepEqual(await circuit(),original);
      await page.unroute('**/circuit-graph',modify);
    }
    await page.locator('#file').setInputFiles(legacy);
    await topology.getByText(/KiCad XML/).waitFor();
    assert.doesNotMatch(await topology.textContent(),/Explicit unloaded markers/);
    assert.deepEqual(errors,[]);
    console.log('KiCad unloaded boundaries: real import, hash/net refusal, and legacy fallback passed.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode=1; });

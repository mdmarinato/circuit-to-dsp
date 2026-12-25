/* Topology report inspection is local and never substitutes for circuit import. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {launchFactoryBrowser} = require('./factory_browser.cjs');

const [fixture, ...targets] = process.argv.slice(2);
const original = JSON.parse(fs.readFileSync(fixture, 'utf8'));

async function check(browser, target, width) {
  const page = await browser.newPage({viewport: {width, height: 900}});
  try {
    const errors = [], work = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(target, {waitUntil:'networkidle'});
    const circuit = () => page.evaluate(() => [
      document.querySelector('#current').textContent, document.querySelector('#net').value,
    ]);
    const active = await circuit();
    const state = () => page.locator('#hierarchy-status').textContent();
    page.on('request', request => work.push(request.url()));
    await page.locator('#pre').click();
    await page.locator('#open-hierarchy-report').click();
    const input = page.locator('#hierarchy-file');
    const dialog = page.locator('#hierarchy-dialog');
    await input.setInputFiles(fixture);
    await page.locator('#hierarchy-status').getByText(/3 sheets · 2 components · 3 nets · 4 contacts/).waitFor();
    assert.match(await state(), /1 cross-instance nets/);
    const sheets = await page.locator('#hierarchy-sheets li').allTextContents();
    assert.ok(sheets[1].includes('/12345678/') && sheets[2].includes('/12345679/'));
    await page.locator('#hierarchy-links a').last().click();
    assert.equal(await page.evaluate(() => document.activeElement.id), 'hierarchy-sheet-2');
    for (const mutate of [
      r => {r.netlist = '.netlist';},
      r => {r.nets[0].cross_instance = false;},
      r => {r.nets[0].contacts[0].sheet_id = '/';},
      r => {r.component_instances.push(r.component_instances[0]);},
    ]) {
      const corrupt = structuredClone(original);
      mutate(corrupt);
      await input.setInputFiles({name:'bad.json',mimeType:'application/json',
                                buffer:Buffer.from(JSON.stringify(corrupt))});
      await page.locator('#hierarchy-status').getByText(/Choose a populated topology-only JSON/).waitFor();
      assert.ok(await page.locator('#hierarchy-results').isHidden());
      assert.deepEqual(await circuit(), active);
    }
    // Hold the actual file read so closing and reopening can be exercised
    // before the asynchronous dialog close event has cleared the old state.
    await page.evaluate(() => {
      const originalText = File.prototype.text;
      File.prototype.text = function () {
        if (this.name !== 'pending.json') return originalText.call(this);
        return new Promise(resolve => { window.finishHierarchyRead = resolve; });
      };
    });
    await input.setInputFiles({
      name:'pending.json', mimeType:'application/json', buffer:Buffer.from(JSON.stringify(original)),
    });
    await page.waitForFunction(() => typeof window.finishHierarchyRead === 'function');
    const reopened = await page.evaluate(async pending => {
      document.querySelector('#hierarchy-close').click();
      document.querySelector('#open-hierarchy-report').click();
      window.finishHierarchyRead(pending);
      await Promise.resolve();
      return {
        status:document.querySelector('#hierarchy-status').textContent,
        hidden:document.querySelector('#hierarchy-results').hidden,
        fileCount:document.querySelector('#hierarchy-file').files.length,
      };
    }, JSON.stringify(original));
    assert.deepEqual(reopened, {status:'', hidden:true, fileCount:0});
    await input.setInputFiles(fixture);
    await page.locator('#hierarchy-status').getByText(/3 sheets · 2 components · 3 nets · 4 contacts/).waitFor();
    await page.keyboard.press('Escape');
    assert.ok(await dialog.isHidden());
    assert.equal(await page.evaluate(() => document.activeElement.id), 'pre');
    assert.deepEqual(await circuit(), active);
    assert.deepEqual(work, []);
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({target,width,files:7,closeReopenRace:true,local:true,activeCircuitUnchanged:true}));
  } finally { await page.close(); }
}

(async () => {
  const browser = await launchFactoryBrowser();
  try {
    for (const [i,url] of targets.entries()) await check(browser, url, [1100,360,320][i]);
  } finally { await browser.close(); }
})().catch(error => {console.error(error);process.exitCode=1;});

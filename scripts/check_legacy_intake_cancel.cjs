/* Delay the legacy signature read to exercise cancellation before detection. */
const assert = require('node:assert/strict');
const {launchFactoryBrowser} = require('./factory_browser.cjs');

async function check(browser, target, width) {
  const page = await browser.newPage({viewport:{width,height:830}});
  page.setDefaultTimeout(5000);
  const graphPosts = [], errors = [];
  try {
    page.on('pageerror', error => errors.push(error.message));
    page.on('request', request => {
      if (request.method() === 'POST' && new URL(request.url()).pathname.endsWith('/circuit-graph'))
        graphPosts.push(request.url());
    });
    await page.addInitScript(() => {
      const slice = File.prototype.slice;
      File.prototype.slice = function (...args) {
        const prefix = slice.apply(this,args);
        if (this.name === 'slow.sch' && args[0] === 0 && args[1] === 96) {
          const read = prefix.text.bind(prefix);
          prefix.text = () => new Promise(resolve => {
            globalThis.releasePrefix = async () => resolve(await read());
          });
        }
        return prefix;
      };
    });
    await page.goto(target, {waitUntil:'networkidle'});
    const status = page.locator('#import-status');
    const convert = page.locator('#convert-file');
    const cancel = page.locator('#cancel-upload');
    const circuit = () => page.evaluate(() => [
      document.querySelector('#current').textContent, document.querySelector('#net').value,
    ]);
    const baseline = await circuit();
    const signature = 'EESchema Schematic File Version 4\n';
    const upload = async (name, bytes) => {
      const chooser = page.waitForEvent('filechooser');
      await convert.click();
      await (await chooser).setFiles({name,mimeType:'text/plain',buffer:Buffer.from(bytes)});
    };
    await upload('slow.sch', signature);
    await page.waitForFunction(() => !!globalThis.releasePrefix);
    assert.equal(await cancel.isVisible(), true, 'Cancel must be visible during signature read');
    await cancel.focus();
    await page.keyboard.press('Enter');
    await page.locator('#import-status[data-state=canceled]').waitFor();
    await page.evaluate(() => globalThis.releasePrefix());
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    assert.equal(await status.getAttribute('data-state'), 'canceled');
    assert.equal(await convert.evaluate(button => button === document.activeElement), true);
    assert.deepEqual(await circuit(), baseline);
    assert.equal(graphPosts.length, 0);
    await upload('legacy.sch', signature);
    await page.locator('#import-status[data-state=unsupported]').waitFor();
    assert.match(await status.innerText(), /KiCad.*XML/i);
    assert.deepEqual(await circuit(), baseline);
    assert.equal(graphPosts.length, 0);
    await upload('new.cir', 'R1 in out 12000\nC1 out 0 100n\n');
    await page.locator('#import-status[data-state=recognized]').waitFor();
    assert.notDeepEqual(await circuit(), baseline);
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({browser:browser.version(),target,width,keyboardCancel:true,
      staleReadIgnored:true,legacyRefusal:true,recovery:true}));
  } finally {
    await page.close();
  }
}

(async () => {
  const browser = await launchFactoryBrowser();
  try {
    for (const [i,target] of process.argv.slice(2).entries())
      await check(browser,target,i === 0 ? 1100 : i === 1 ? 360 : 320);
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode=1;});

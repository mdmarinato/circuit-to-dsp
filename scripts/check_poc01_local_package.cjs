// Silent file:// smoke for a packaged POC-01; never chooses a file or plays audio.
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium, firefox} = require('playwright');

async function main() {
  const [file, engine, executablePath] = process.argv.slice(2);
  assert.ok(file && ['chromium','firefox'].includes(engine) && executablePath,
    'Usage: node scripts/check_poc01_local_package.cjs HTML chromium|firefox BROWSER');
  const browser = await ({chromium, firefox}[engine]).launch({executablePath});
  try {
    const ctx = await browser.newContext({offline:true, viewport:{width:360,height:760}});
    const page = await ctx.newPage();
    await page.addInitScript(() => {
      window.__audioStarts = 0;
      for (const name of ['AudioContext','webkitAudioContext']) {
        if (window[name]) Object.defineProperty(window, name, {configurable:true, value:function () {
          window.__audioStarts++;
          throw new Error('Unexpected attempt to create an audio context');
        }});
      }
    });
    const entries = [], errors = [];
    const url = pathToFileURL(path.resolve(file)).href;
    page.on('request', request => entries.push(request.url()));
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => {
      if (message.type() === 'error') errors.push(message.text());
    });
    await page.goto(url);
    assert.equal(await page.locator('h1').textContent(), 'BMC011 Wave Animator');
    assert.equal(await page.getByRole('slider').count(), 3);
    const pot = page.locator('#pot-a'), state = page.locator('#probe');
    assert.equal(await pot.inputValue(), '50');
    await pot.press('ArrowRight');
    assert.equal(await pot.inputValue(), '51');
    assert.equal(await pot.getAttribute('aria-valuetext'), '51 kΩ');
    assert.equal(await state.locator('option').count(), 5);
    await state.selectOption('2');
    assert.equal(await state.inputValue(), '2');
    assert.equal(await page.locator('#play').isDisabled(), true);
    assert.equal(await page.locator('#stop').isDisabled(), true);
    assert.match(await page.locator('#status').textContent(), /No file selected/);
    assert.match(await page.locator('#rate-a').textContent(), /Hz nominal/);
    assert.equal(await page.locator('.dial').first().evaluate(node => getComputedStyle(node)
      .getPropertyValue('--turn').trim()), '-121.23deg');
    assert.equal(await page.locator('#studio-link').getAttribute('href'), null);
    const results = await page.evaluate(() => ({
      resources: performance.getEntriesByType('resource').length,
      audio_context_attempts: window.__audioStarts,
      horizontal_overflow: document.documentElement.scrollWidth > innerWidth,
    }));
    assert.deepEqual(results, {resources:0, audio_context_attempts:0, horizontal_overflow:false});
    assert.ok(entries.every(entry => entry === url), JSON.stringify(entries));
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({engine, version:browser.version(), silent_file_preview:'passed', ...results}));
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });

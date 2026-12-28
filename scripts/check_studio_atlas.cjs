/* Independent browser acceptance check for the Studio Library's visual circuit map. */
const assert = require('node:assert/strict');
const {launchFactoryBrowser} = require('./factory_browser.cjs');
const [target] = process.argv.slice(2);
const address = new URL(target);
assert.ok(address.protocol === 'file:' || (address.protocol === 'http:' && address.hostname === '127.0.0.1'));

function checkTargets() {
  const modal = document.querySelector('#library');
  const entries = modal.querySelector('#entries');
  const buttons = [...entries.querySelectorAll('button[data-id]:not(:disabled)')];
  const targets = buttons.map(button => ({
    id: button.dataset.id,
    width: button.getBoundingClientRect().width,
    height: button.getBoundingClientRect().height,
    animations: button.getAnimations().length,
  }));
  const horizontalOverflow = [modal, entries, document.documentElement]
    .filter(element => element.scrollWidth - element.clientWidth > 1)
    .map(element => element.id || element.tagName);
  return {
    targets, horizontalOverflow,
    shellOverflow: modal.scrollHeight - modal.clientHeight,
    catalogOverflows: entries.scrollHeight > entries.clientHeight,
    footerVisible: modal.querySelector('.library-footer').getBoundingClientRect().bottom
      <= modal.getBoundingClientRect().bottom,
  };
}

async function check(browser, width) {
  const page = await browser.newPage({
    viewport: {width, height: 820},
    hasTouch: width < 400,
    isMobile: width < 400 && browser.browserType().name() === 'chromium',
    reducedMotion: 'reduce',
  });
  const errors = [], network = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => network.push({url: request.url(), method: request.method()}));
  try {
    await page.goto(target, {waitUntil: 'networkidle'});
    await page.addScriptTag({
      path: process.env.AXE_CORE || require.resolve('axe-core/axe.min.js'),
    });
    const catalog = await page.evaluate(() => library.map(({id, name, category, mode}) => ({
      id, name, category, mode,
    })));
    const initial = await page.locator('#current').innerText();
    const dialog = page.locator('#library');
    const entryButtons = dialog.locator('#entries button[data-id]');
    const search = dialog.getByRole('searchbox');
    const live = dialog.locator('#library-search-status');
    const openLibrary = async () => {
      await page.locator('#pre').focus();
      await page.keyboard.press('Enter');
      assert.ok(await dialog.isVisible());
      assert.equal(await page.evaluate(() => document.activeElement.id), 'search');
    };

    const afterLoad = network.length;
    await openLibrary();
    assert.equal(await entryButtons.count(), catalog.length, 'one result per catalog model');
    assert.deepEqual(
      (await entryButtons.evaluateAll(buttons => buttons.map(b => b.dataset.id))).sort(),
      catalog.map(item => item.id).sort());
    const offline = address.protocol === 'file:';
    for (const item of catalog.filter(item => item.mode === 'module')) {
      const module = dialog.locator(`button[data-id="${item.id}"]`);
      assert.equal(await module.isDisabled(), offline);
      if (offline) assert.match(await module.innerText(), /Requires local service/i);
    }
    const current = dialog.locator('#entries button[aria-current=true]');
    assert.equal(await current.count(), 1, 'the current model has one accessible identity');
    assert.ok((await current.innerText()).includes(initial));
    const sizes = await page.evaluate(checkTargets);
    assert.deepEqual(sizes.horizontalOverflow, [], 'Library must fit without horizontal scrolling');
    if (width === 360) {
      assert.ok(sizes.catalogOverflows, 'Long catalog still has its own scroll region');
      assert.ok(sizes.shellOverflow <= 1, 'Collapsed mobile library only needs the catalog scrollbar');
      assert.ok(sizes.footerVisible, 'Library actions stay visible under the catalog');
    }
    for (const item of sizes.targets) {
      assert.ok(item.width >= 44 && item.height >= 44, JSON.stringify(item));
      assert.equal(item.animations, 0, `reduced-motion bubble ${item.id}`);
    }
    const violations = await page.evaluate(async () => (await axe.run('#library', {
      runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa']},
    })).violations.map(({id, nodes}) => ({id, targets: nodes.map(node => node.target)})));
    assert.deepEqual(violations, [], 'Library accessibility / contrast');

    const chosen = catalog.find(item => item.id === 'rc-high-pass');
    const filter = dialog.locator('#categories').getByRole('button', {name: chosen.category, exact: true});
    await filter.click();
    assert.equal(await filter.getAttribute('aria-pressed'), 'true');
    assert.deepEqual(
      (await entryButtons.evaluateAll(nodes => nodes.map(n => n.dataset.id))).sort(),
      catalog.filter(item => item.category === chosen.category).map(item => item.id).sort());
    await search.fill('not-a-circuit-atlas-9876');
    assert.equal(await entryButtons.count(), 0);
    assert.match(await live.innerText(), /No circuit results/i);
    await page.keyboard.press('Enter');
    assert.ok(await dialog.isVisible(), 'empty search cannot select anything');
    await search.fill(chosen.name);
    assert.equal(await entryButtons.count(), 1);
    assert.match(await live.innerText(), /Press Enter to open/i);
    await page.keyboard.press('Enter');
    await dialog.waitFor({state: 'hidden'});
    assert.equal(await page.locator('#current').innerText(), chosen.name);
    assert.equal(await page.evaluate(() => document.activeElement.id), 'pre');
    assert.equal(await page.locator('#play').getAttribute('aria-pressed'), 'false');

    await openLibrary();
    await page.keyboard.press('Escape');
    await dialog.waitFor({state: 'hidden'});
    assert.equal(await page.evaluate(() => document.activeElement.id), 'pre');
    assert.equal(await page.locator('#current').innerText(), chosen.name);
    await openLibrary();
    // Real pointer activation of the canonical model, not an in-page test call.
    const next = dialog.locator('#entries button[data-id=rc-low-pass]');
    if (width < 400) await next.tap();
    else await next.click();
    await dialog.waitFor({state: 'hidden'});
    assert.equal(await page.locator('#current').innerText(), 'RC low-pass');
    assert.equal(await page.locator('#play').getAttribute('aria-pressed'), 'false');
    const discoveryRequests = network.slice(afterLoad).filter(({url, method}) => {
      // Chromium may revalidate the initial local stylesheet while opening a file:// dialog.
      return !(offline && method === 'GET' && url.split('?')[0] === new URL('studio.css', address).href);
    });
    assert.deepEqual(discoveryRequests, [], 'opening/filtering local examples has no additional dependencies');

    await openLibrary();
    const [chooser] = await Promise.all([
      page.waitForEvent('filechooser'),
      dialog.getByRole('button', {name: 'Import circuit', exact: true}).click(),
    ]);
    await chooser.setFiles({
      name: 'atlas-import-check.cir', mimeType: 'text/plain',
      buffer: Buffer.from('R1 in out 10000\nC1 out 0 0.0000001\n'),
    });
    await dialog.waitFor({state: 'hidden'});
    await page.locator('#import-status[data-state=recognized]').waitFor();
    assert.equal(await page.locator('#current').innerText(), 'atlas-import-check.cir');
    assert.equal(await page.locator('#play').getAttribute('aria-pressed'), 'false');
    if (!offline) {
      await openLibrary();
      await page.click('#stock-open');
      const draft = page.locator('#stock-list');
      await page.click('#part-reader summary');
      const photo = await page.evaluate(() => {
        const canvas = document.createElement('canvas');
        canvas.width = 360;
        canvas.height = 132;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#e8c995';
        ctx.fillRect(0,0,360,132);
        ['#804020','black','orange','#c6a133'].forEach((color,i) => {
          ctx.fillStyle = color;
          ctx.fillRect(65 + i*50,0,16,132);
        });
        return canvas.toDataURL().split(',')[1];
      });
      await page.locator('#part-file').setInputFiles({
        name:'resistor.png', mimeType:'image/png', buffer:Buffer.from(photo,'base64'),
      });
      await page.click('#part-read');
      const use = page.getByRole('button', {name:'Use reading · R 10000 1'});
      await use.waitFor();
      assert.equal(await draft.inputValue(), '', 'readings require confirmation');
      await use.click();
      assert.equal(await draft.inputValue(), 'R 10000 1');
      await page.click('#stock-clear');
      await page.click('#part-reader summary');
      const beforeImport = network.length;
      await page.locator('#stock-file').setInputFiles({
        name: 'parts.csv', mimeType: 'text/csv',
        buffer: Buffer.from('type,value,qty\nR,10k,1\nC,100n,1\n'),
      });
      await page.locator('#stock-imports td').first().waitFor();
      assert.equal(network.length, beforeImport, 'CSV preview stays local');
      await draft.fill('R 10k 1\nC 100n -1');
      await page.click('#stock-compare');
      await page.locator('#stock-list[aria-invalid=true]').waitFor();
      assert.equal(await draft.evaluate(el => el.value.slice(el.selectionStart,el.selectionEnd)), 'C 100n -1');
      await draft.fill('R 10k 1\nC 100n 1');
      await page.click('#stock-compare');
      await page.locator('#stock-results article').first().waitFor();
      assert.equal(await page.evaluate(() => document.activeElement.id), 'stock-output-title');
      assert.match(await page.innerText('#stock-output-title'), /^2 complete/);
      await page.locator('#stock-results summary').first().click();
      const issues = await page.evaluate(async () => (await axe.run('#stock-dialog', {
        runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']},
      })).violations.map(v => [v.id, v.nodes.map(n => n.target)]));
      assert.deepEqual(issues, [], 'Parts planner accessibility');
      assert.ok(await page.locator('#stock-dialog').evaluate(el => el.scrollWidth <= el.clientWidth + 1));
      await page.getByRole('button', {name:'Open simulation · RC high-pass'}).click();
      assert.equal(await page.innerText('#current'), 'RC high-pass');
    }
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({
      route: address.protocol === 'file:' ? 'file://' : address.pathname,
      width, catalogModels: catalog.length,
      checkedTargetCount: sizes.targets.length, minimumTargetHeight: Math.min(...sizes.targets.map(t => t.height)),
      shellOverflow: sizes.shellOverflow, footerVisible: sizes.footerVisible,
      axeViolations: violations.length, discoveryRequests: discoveryRequests.length, importState: 'recognized', autoplay: false,
    }));
  } finally { await page.close(); }
}

(async () => {
  const browser = await launchFactoryBrowser();
  try {
    for (const width of [360, 1100]) await check(browser, width);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });

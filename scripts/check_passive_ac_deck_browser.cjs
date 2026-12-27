/* Opt-in browser check using original upstream passive AC decks. */
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');
const {launchFactoryBrowser} = require('./factory_browser.cjs');

const [url, input, suite = 'spice-lite'] = process.argv.slice(2);
assert.ok(url && input && ['spice-lite', 'tutorial'].includes(suite),
  'Pass the loopback origin, source directory and optional tutorial suite.');
const origin = new URL(url);
assert.ok(['127.0.0.1', 'localhost', '[::1]'].includes(origin.hostname), 'Loopback only.');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const inputHashes = {
  rc_discharge_uic:'111f2a68e159f066b17e19e99f0cc1d94033263613a4a4a176274aa357dae85b',
  rc_lowpass:'11a7f97cfe1a5fa4a7b68ff84225ac61ea81bfbd1e31c5c6ecb0fa73995a8f95',
  rl_highpass:'29e7cbc622349bb99fc5ffd7a347449d2aff8234a6f75b5d558cd58dee8f502d',
  rlc_bandpass:'54091da7104d7750a0c1901886fc76f44e650768faeae46da9e4e151783a3dec',
  sallen_key_lp:'b5cadf7001a296627b6ad087f2615e217d980dfc315b4a90c5dae241d85678ab',
  'spicesharp-ac':'9357299ada9c0b779d96c6410efb15e7816c5b122783012c70b62fb5e7b0cca1',
  'spice-ts-native-ac':'164a263885d1006f22a1eb5f71ad825dfd9dd9f5d682d3f6a3d235b15c56a87f',
};
const accepted = suite === 'tutorial' ? ['spicesharp-ac'] : ['rc_lowpass', 'rl_highpass', 'rlc_bandpass'];
const refused = suite === 'tutorial' ? ['spice-ts-native-ac'] : ['sallen_key_lp', 'rc_discharge_uic'];

async function check(browser, mount) {
  const page = await browser.newPage({acceptDownloads:true});
  page.setDefaultTimeout(10000);
  const errors = [], conversions = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (request.method() === 'POST' && new URL(request.url()).pathname === mount + 'convert')
      conversions.push(request.postDataBuffer().toString('utf8'));
  });
  const receipt = {mount, browser:browser.version(), accepted:[], refused:[]};
  async function open(name) {
    const filename = name + '.cir';
    const buffer = await fs.readFile(path.join(input, filename));
    const hash = sha(buffer);
    assert.equal(hash, inputHashes[name], 'Use the original pinned deck: ' + filename);
    const pending = page.waitForResponse(r => r.request().method() === 'POST' &&
      new URL(r.url()).pathname === mount + 'circuit-graph');
    const chooser = page.waitForEvent('filechooser');
    await page.locator('#convert-file').click();
    await (await chooser).setFiles({name:filename, mimeType:'text/plain', buffer});
    return {hash, response:await pending};
  }
  try {
    await page.goto(new URL(mount, origin).href);
    const editor = page.locator('#net');
    for (const name of accepted) {
      const before = conversions.length;
      const {hash, response} = await open(name);
      assert.equal(response.status(), 200, name);
      const graphReply = await response.json();
      await page.locator('#import-status[data-state=recognized]').waitFor();
      await page.locator('#export').waitFor();
      assert.equal(conversions.length, before + 1, name);
      // Studio sends normalized literal rows with live control values, not the import envelope.
      const sent = conversions[before].split('\n').map(row => row.split(/\s+/));
      assert.deepEqual(sent.map(([ref,a,b,value]) => [ref.toLowerCase(),a,b,Number(value)]),
        graphReply.graph.components.map(part =>
          [part.id.toLowerCase(), ...part.pins.map(pin => pin.node), part.value]));
      assert.ok(sent.every(row => row.length === 4));
      assert.equal(await editor.inputValue(), graphReply.netlist);
      const pendingVult = page.waitForEvent('download');
      await page.locator('#export').click();
      const download = await pendingVult;
      assert.match(download.suggestedFilename(), /\.vult$/i);
      const code = await fs.readFile(await download.path());
      assert.match(code.toString(), /fun filter_sample/);
      await page.locator('#t1').click();
      const disclosure = page.locator('#graph-evidence');
      if (!(await disclosure.evaluate(node => node.open))) await disclosure.locator('summary').click();
      const notice = await page.locator('#graph-envelope').innerText();
      const {test_source:source, ac_sweep:sweep} = graphReply.graph.native_spice;
      const expectedLines = suite === 'tutorial' ? [3, 7] : [2, sweep.line];
      assert.deepEqual([source.line, sweep.line], expectedLines);
      assert.equal(notice, `Test source ${source.reference} (line ${source.line}) and AC sweep (line ${sweep.line}) were not run. Only the passive circuit was imported.`);
      const rows = await page.locator('#graph-sources li').allTextContents();
      assert.equal(rows.length, graphReply.graph.components.length);
      for (const [index, {origin}] of graphReply.graph.components.entries()) {
        const expected = [origin.reference, 'SPICE AC deck', 'line ' + origin.line,
          ...Object.entries(origin.pin_nets).map(([pin, net]) => 'pin ' + pin + ' → ' + net),
          'SPICE value ' + origin.value_label].join(' · ');
        assert.equal(rows[index], expected);
      }
      const pendingGraph = page.waitForEvent('download');
      await page.locator('#save-graph').click();
      const graph = JSON.parse(await fs.readFile(await (await pendingGraph).path(), 'utf8'));
      assert.equal(graph.native_spice.source_sha256, hash);
      assert.deepEqual(graph, graphReply.graph);
      receipt.accepted.push({name, source_sha256:hash, vult_sha256:sha(code), notice, rows});
    }
    const retained = await editor.inputValue(), before = conversions.length;
    for (const name of refused) {
      const {hash,response} = await open(name);
      assert.equal(response.status(), 422, name);
      await page.locator('#import-status[data-state=failed],#import-status[data-state=unsupported]').waitFor();
      assert.equal(await editor.inputValue(), retained);
      receipt.refused.push({name, source_sha256:hash, status:422});
    }
    assert.equal(conversions.length, before);
    assert.deepEqual(errors, []);
    return receipt;
  } finally {
    await page.close();
  }
}

(async () => {
  const browser = await launchFactoryBrowser();
  try {
    const root = await check(browser, '/');
    const sub = await check(browser, '/circuit2vult/');
    assert.deepEqual(root.accepted, sub.accepted);
    assert.deepEqual(root.refused, sub.refused);
    console.log(JSON.stringify([root, sub], null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});

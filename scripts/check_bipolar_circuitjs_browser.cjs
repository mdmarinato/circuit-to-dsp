/* Exercise read-only original circuit intake, with media playback disabled. */
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const fs = require('node:fs/promises');
const {chromium} = require('playwright');

const [url, file, mode = "bipolar"] = process.argv.slice(2);
assert.ok(url && file, 'Pass the local Studio URL and original drawing.');
const origin = new URL(url);
assert.ok(['127.0.0.1', 'localhost', '[::1]'].includes(origin.hostname), 'Loopback only.');
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const profiles = {
  bipolar: {
    filename:'relaxosc.txt', kind:'circuitjs_bipolar_inspection', download:'oscillator-inspection.json',
    hash:'65227fec8af312c46f41e5838d7cbba6091e577e259393628a3994eccc6a400d',
    before:'c 304 304 208 304', after:'c 208 304 304 304', status:/Stored capacitor: -1\.568 V/,
  },
  asc: {
    filename:'Knee Control DRC.asc', kind:'ltspice_asc_inspection', download:'ltspice-inspection.json',
    hash:'f8321c039790753958857ae36ac4951e9b553ffdd59649e384877a0e27ec6041',
    before:'Version 4', after:'Version 9', status:/200 symbol placements/, symbolCount:200,
    mimeType:'application/octet-stream', requestMime:'application/vnd.ltspice.asc',
  },
  'asc-wave': {
    filename:'Circuit_complet_avec_Adaptation.asc', kind:'ltspice_asc_inspection', download:'ltspice-inspection.json',
    hash:'8ab3baefd7459d31b1551e2914b302cc89b46dea6a97a5e5392f2fa339ea4e60',
    before:'Version 4', after:'Version 9', status:/38 symbol placements/, symbolCount:38, waveCount:2,
    mimeType:'application/octet-stream', requestMime:'application/vnd.ltspice.asc',
  },
  timer: {
    filename:'555square.txt', kind:'circuitjs_timer_feedback_inspection', download:'555-inspection.json',
    hash:'3b06c96614a7414c7c9fd572d4865f96f10f56d53e5e2c17b44ef9e1040e59da',
    before:'112 64 0 1000000', after:'112 64 0 10000', status:/the DISCH pin is not connected/,
  },
};
assert.ok(Object.hasOwn(profiles,mode),'Unknown inspection profile.');
const profile=profiles[mode];

async function check(browser, mount, original, altered) {
  const page = await browser.newPage({acceptDownloads:true});
  const errors = [];
  let convertRequests = 0;
  await page.addInitScript(() => {
    window.playbackAttempts = 0;
    HTMLMediaElement.prototype.play = () => {
      window.playbackAttempts++;
      return Promise.reject(new Error('Playback is not part of this check.'));
    };
  });
  await page.route('**/*', r => (new URL(r.request().url()).origin !== origin.origin ||
    r.request().resourceType() === 'media') ? r.abort() : r.continue());
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', r => {
    if (r.method()==='POST' && new URL(r.url()).pathname === mount+'convert') convertRequests++;
  });
  async function upload(buffer) {
    const pending = page.waitForResponse(r => r.request().method() === 'POST' &&
      new URL(r.url()).pathname === mount+'circuit-graph');
    const chooser = page.waitForEvent('filechooser');
    await page.locator('#convert-file').click();
    await (await chooser).setFiles({name:profile.filename,mimeType:profile.mimeType || 'text/plain',buffer});
    return await pending;
  }
  try {
    await page.goto(new URL(mount, origin).href);
    const net = page.locator('#net');
    const prior = await net.inputValue();
    assert.ok(prior.trim(), 'The current Studio circuit must already be present.');
    const before = convertRequests;
    const response = await upload(original);
    assert.equal(response.status(),200);
    if(profile.requestMime) assert.equal(response.request().headers()['content-type'],profile.requestMime);
    const body = await response.json();
    assert.equal(body.kind,profile.kind);
    const status = await page.locator('#import-status[data-state=inspected]').innerText();
    assert.match(status,profile.status);
    assert.match(status,/No (simulation or )?DSP export/);
    assert.equal(await net.inputValue(),prior);
    assert.equal(convertRequests,before);
    const trigger = page.waitForEvent('download');
    await page.locator('#save-graph').click();
    const download = await trigger;
    assert.equal(download.suggestedFilename(),profile.download);
    const report = JSON.parse(await fs.readFile(await download.path(),'utf8'));
    assert.deepEqual(report,body.inspection);
    assert.equal(report.source_sha256,digest(original));
    assert.equal(report.export_ready,false);
    assert.equal(report.simulation_executed,false);
    if(profile.symbolCount){
      assert.equal(report.encoding,'Windows-1252 fallback');
      assert.equal(report.symbol_instances,profile.symbolCount);

      if(profile.waveCount){
        assert.equal(report.wave_output_directives,profile.waveCount);
        assert.match(status,/Waveform output commands were not run/);
        assert.doesNotMatch(status,/\.wav\b/i);
        assert.doesNotMatch(JSON.stringify(report),/\.wav\b/i);
      }
      assert.equal(report.connectivity_verified,false);
      assert.equal(report.model_libraries_loaded,false);
    }
    const negative = await upload(altered);
    assert.equal(negative.status(),422);
    await page.locator('#import-status[data-state=failed]').waitFor();
    assert.equal(await net.inputValue(),prior);
    assert.equal(convertRequests,before);
    assert.equal(await page.locator('#save-graph').isVisible(),false);
    if(profile.symbolCount){
      const endpoint=new URL(mount+'circuit-graph',origin).href;
      await page.route(endpoint,async route=>{
        const upstream=await route.fetch();
        const changed=await upstream.json();
        changed.inspection.source_sha256='0'.repeat(64);
        await route.fulfill({response:upstream,json:changed});
      });
      assert.equal((await upload(original)).status(),200);
      await page.locator('#import-status[data-state=failed]').getByText(
        'The LTspice inspection did not match the uploaded file.').waitFor();
      assert.equal(await page.locator('#save-graph').isVisible(),false);
      assert.equal(await net.inputValue(),prior);
      assert.equal(convertRequests,before);
    }

    assert.equal(await page.evaluate(() => window.playbackAttempts),0);
    assert.deepEqual(errors,[]);
    return {mount, browser:browser.version(), source_sha256:report.source_sha256,
      saturation_limits_v:report.saturation_limits_v, saved_capacitor_v:report.timing_capacitor?.saved_voltage_v,
      symbol_instances:report.symbol_instances, wave_output_directives:report.wave_output_directives,
      timing_feedback:report.timer?.timing_feedback, discharge_pin_connected:report.timer?.discharge_pin_connected,
      negative_status:negative.status(), wrong_digest_rejected:!!profile.symbolCount || undefined,
      convert_requests_during_inspection:0, prior_circuit_retained:true};
  } finally {
    await page.close();
  }
}

(async () => {
  const original = await fs.readFile(file);
  assert.equal(digest(original),profile.hash);
  const offset=original.indexOf(Buffer.from(profile.before));
  assert.notEqual(offset,-1);
  const altered=Buffer.concat([original.subarray(0,offset),Buffer.from(profile.after),
    original.subarray(offset+Buffer.byteLength(profile.before))]);
  assert.notDeepEqual(altered,original);
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || '/usr/bin/chromium',
    args:['--mute-audio']});
  try {
    const result = [];
    for (const mount of ['/','/circuit2vult/']) result.push(await check(browser,mount,original,altered));
    process.stdout.write(JSON.stringify(result,null,2)+'\n');
  } finally {
    await browser.close();
  }
})().catch(e => {console.error(e);process.exitCode=1;});

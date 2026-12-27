/* Local-only POC-01 UI acceptance; PCM is a numeric impulse fixture, not music. */
const assert = require('node:assert/strict');
const {launchFactoryBrowser} = require('./factory_browser.cjs');
const [target, studio, poc00] = process.argv.slice(2);
const fs = require('node:fs');
const rootUrl = new URL(target);
assert.ok(rootUrl.protocol === 'file:' || rootUrl.hostname === '127.0.0.1');

function fixture(channels = 1) {
  const frames = 14400;
  const bytes = Buffer.alloc(44 + 2 * channels * frames);
  bytes.write('RIFF', 0); bytes.writeUInt32LE(bytes.length - 8, 4);
  bytes.write('WAVEfmt ', 8); bytes.writeUInt32LE(16, 16);
  bytes.writeUInt16LE(1, 20); bytes.writeUInt16LE(channels, 22);
  bytes.writeUInt32LE(48000, 24); bytes.writeUInt32LE(96000 * channels, 28);
  bytes.writeUInt16LE(2 * channels, 32); bytes.writeUInt16LE(16, 34);
  bytes.write('data', 36); bytes.writeUInt32LE(bytes.length - 44, 40);
  for (const [frame, level] of [[101, 4096], [802, -4096], [4400, 8192]]) {
    bytes.writeInt16LE(level, 44 + 2 * channels * frame);
  }
  return bytes;
}

async function configure(page) {
  await page.addInitScript(() => {
    const NativeContext = window.AudioContext || window.webkitAudioContext;
    const NativeSource = window.AudioBufferSourceNode;
    const start = NativeSource.prototype.start, stop = NativeSource.prototype.stop;
    const resume = NativeContext.prototype.resume;
    window.__audio = {starts: [], stops: 0, microphones: 0, contexts: 0, holdResume: false, resumes: []};
    NativeContext.prototype.resume = function (...args) {
      if (window.__audio.holdResume) {
        const resumeNative = () => resume.apply(this, args);
        return new Promise((resolve, reject) => {
          window.__audio.resumes.push(() => resumeNative().then(resolve, reject));
        });
      }
      return resume.apply(this, args);
    };
    NativeSource.prototype.start = function (...args) {
      const values = this.buffer?.getChannelData(0);
      const view = values ? new Uint32Array(values.buffer, values.byteOffset, values.length) : [];
      let hash = 2166136261;
      for (const value of view) hash = Math.imul(hash ^ value, 16777619);
      window.__audio.starts.push({hash, frames: view.length});
      // Keep numeric acceptance stimuli inaudible while observing exact submitted samples.
      this.disconnect();
      return start.apply(this, args);
    };
    NativeSource.prototype.stop = function (...args) {
      window.__audio.stops++;
      return stop.apply(this, args);
    };
    window.AudioContext = class extends NativeContext {
      constructor(...args) { super(...args); window.__audio.contexts++; }
      get state() { return window.__audio.holdResume ? 'suspended' : super.state; }
    };
    if ('webkitAudioContext' in window) window.webkitAudioContext = window.AudioContext;
    const read = File.prototype.arrayBuffer;
    File.prototype.arrayBuffer = function (...args) {
      if (this.name !== 'delayed.wav') return read.apply(this, args);
      return new Promise((resolve, reject) => {
        window.__finishDelayedFile = () => read.apply(this, args).then(resolve, reject);
      });
    };
    if (navigator.mediaDevices) navigator.mediaDevices.getUserMedia = () => {
      window.__audio.microphones++;
      return Promise.reject(new Error('Microphone access is out of scope'));
    };
  });
}

async function check(browser, width) {
  const context = await browser.newContext({viewport: {width, height: 820}, isMobile: width < 400 && browser.browserType().name() === 'chromium', reducedMotion: 'reduce', hasTouch: width < 400});
  const page = await context.newPage();
  const errors = [], requests = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => requests.push({method: request.method(), url: request.url()}));
  const watch = () => page.evaluate(() => window.__audio);
  const loc = id => page.locator(`#${id}`);
  const play = loc('play'), stop = loc('stop'), probe = loc('probe');
  const measurement = loc('measurement'), file = loc('source-file');
  const load = (name, buffer) => file.setInputFiles({name, mimeType: 'audio/wav', buffer});
  try {
    await configure(page);
    await page.goto(target, {waitUntil: 'networkidle'});
    assert.match(await page.locator('h1').innerText(), /BMC011|Waveform Animator/i);
    assert.equal(await loc('studio-link').evaluate(link => link.href), studio ||
      new URL('../circuit-studio.html', rootUrl).href);
    for (const id of ['pot-a', 'pot-b', 'pot-c', 'probe', 'source-file', 'play', 'stop']) {
      const box = await loc(id).boundingBox();
      assert.ok(box && box.height >= 44, `${id} should have at least 44px target height`);
    }
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, 'no horizontal overflow');
    assert.match(await measurement.innerText(), /V\b|volts/i);
    assert.equal((await watch()).starts.length, 0);
    assert.equal((await watch()).contexts, 0, 'audio context starts only on request');
    assert.match(await page.locator('body').innerText(), /fixed OUT[\s\S]+does not expose these sliders/i);
    assert.match(await page.locator('body').innerText(), /20 Hz high-pass[\s\S]+raw volts/i);
    const requestedOnLoad = requests.length;
    assert.ok(requests.every(({url}) => new URL(url).origin === rootUrl.origin), 'no remote image request');
    const dials = [];
    for (const channel of ['a', 'b', 'c']) {
      const pot = loc('pot-' + channel);
      assert.equal(await pot.getAttribute('type'), 'range');
      const box = await pot.boundingBox();
      assert.ok(box.width >= 44 && box.height >= 44);
      dials.push(box);
    }
    if (width >= 760) assert.ok(dials[0].y < dials[1].y && dials[1].y < dials[2].y, 'original-inspired stack on desktop');
    else assert.ok(dials[0].x < dials[1].x && dials[1].x < dials[2].x, 'reflowed bank on mobile');
    const firstPot = loc('pot-a');
    await firstPot.scrollIntoViewIfNeeded();
    const knob = await firstPot.boundingBox();
    const center = {x: knob.x + knob.width / 2, y: knob.y + knob.height / 2};
    const beforeDrag = Number(await firstPot.inputValue());
    await page.mouse.move(center.x, center.y);
    await page.mouse.down();
    assert.equal(Number(await firstPot.inputValue()), beforeDrag, 'picking up dial does not jump');
    await page.mouse.move(center.x, center.y - 30, {steps: 5});
    await page.mouse.up();
    const afterDrag = Number(await firstPot.inputValue());
    assert.ok(afterDrag > beforeDrag, 'dragging up increases resistance');
    if (width < 400) await page.touchscreen.tap(center.x, center.y);
    else await page.mouse.click(center.x, center.y);
    assert.equal(Number(await firstPot.inputValue()), afterDrag, 'center tap only focuses');
    const tap = {x: center.x, y: center.y - Math.round(knob.height * .36)};
    if (width < 400) await page.touchscreen.tap(tap.x, tap.y);
    else await page.mouse.click(tap.x, tap.y);
    assert.ok(Math.abs(Number(await firstPot.inputValue()) - 500) <= 15, 'single tap on upper dial sets midrange');
    assert.match(await firstPot.getAttribute('aria-valuetext'), /kΩ/);
    for (const channel of ['a', 'b', 'c']) {
      const pot = loc('pot-' + channel);
      assert.ok(await pot.isVisible() && await loc('rate-' + channel).isVisible());
      await pot.focus();
      assert.match(await pot.getAttribute('aria-valuetext'), /kΩ/);
      const rate = loc('rate-' + channel);
      const priorRate = await rate.innerText();
      assert.match(priorRate, /Hz/);
      const prior = await pot.inputValue();
      await page.keyboard.press('ArrowRight');
      assert.notEqual(await pot.inputValue(), prior);
      await page.keyboard.press('Home');
      assert.ok(parseFloat(await rate.innerText()) > parseFloat(priorRate), 'minimum resistance increases LFO rate');
      assert.equal(await pot.evaluate(element => document.activeElement === element), true);
    }
    await load('numeric-impulses.wav', fixture());
    await page.waitForFunction(() => document.querySelector('#status').textContent.includes('numeric-impulses.wav'));
    const playOnce = async () => {
      const prior = (await watch()).starts.length;
      await play.focus();
      await page.keyboard.press('Enter');
      await page.waitForFunction(count => window.__audio.starts.length === count + 1, prior);
      return (await watch()).starts.at(-1);
    };
    // Delay the first AudioContext resume, then switch probes before it resolves.
    const outputProbe = await probe.inputValue();
    const pendingLfo = await probe.locator('option').evaluateAll(options => options.find(option => /LFO/i.test(option.textContent))?.value);
    assert.ok(pendingLfo);
    await page.evaluate(() => { window.__audio.holdResume = true; });
    await play.click();
    await page.waitForFunction(() => window.__audio.resumes.length === 1);
    await probe.selectOption(pendingLfo);
    await page.evaluate(async () => {
      window.__audio.holdResume = false;
      await window.__audio.resumes.shift()();
    }).catch(error => {
      // Deliberate close on cancellation may reject native resume.
      if (!/closed|close/i.test(error.message)) throw error;
    });
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    assert.equal((await watch()).starts.length, 0, 'a stale pending listen cannot play after probe switch');
    await probe.selectOption(outputProbe);
    const first = await playOnce();
    const exactModel = await page.evaluate(() => {
      const model = liveModels.module;
      const settings = [...document.querySelectorAll('#pots input')].map(el => Number(el.value));
      const state = model.init(), frames = 14400, rendered = new Float32Array(frames);
      const impulses = {101: 4096, 802: -4096, 4400: 8192};
      for (let i = 0; i < frames; i++) {
        const raw = model.sample(state, 3 * (impulses[i] ?? 0) / 32768, settings, 0);
        rendered[i] = Math.fround(raw) / 11;
      }
      let hash = 2166136261;
      for (const value of new Uint32Array(rendered.buffer)) hash = Math.imul(hash ^ value, 16777619);
      return {hash, frames};
    });
    assert.deepEqual(first, exactModel, 'OUT buffer matches shared Studio nominal kernel');
    if (await stop.isEnabled()) await stop.click();
    const second = await playOnce();
    assert.deepEqual(second, first, 'same controls + source replay same buffer');
    if (await stop.isEnabled()) await stop.click();
    await load('reject-stereo.wav', fixture(2));
    await page.waitForFunction(() => /mono|unsupported|reject|invalid/i.test(document.querySelector('#status').textContent));
    const retained = await playOnce();
    assert.deepEqual(retained, first, 'invalid file does not replace accepted source');
    if (await stop.isEnabled()) await stop.click();
    const delayed = fixture();
    delayed.fill(0, 44);
    await load('delayed.wav', delayed);
    await page.waitForFunction(() => typeof window.__finishDelayedFile === 'function');
    assert.ok(await play.isDisabled(), 'new file read cannot play stale selection');
    await load('latest.wav', fixture());
    await page.waitForFunction(() => document.querySelector('#status').textContent.includes('latest.wav'));
    await page.evaluate(async () => window.__finishDelayedFile());
    assert.match(await loc('status').innerText(), /latest.wav/);
    assert.deepEqual(await playOnce(), first, 'late earlier file cannot replace accepted newer source');
    if (await stop.isEnabled()) await stop.click();
    const lfo = await probe.locator('option').evaluateAll(options => options.find(option => /LFO/i.test(option.textContent))?.value);
    assert.ok(lfo, 'LFO is selectable for visual inspection');
    await probe.selectOption(lfo);
    assert.ok(await play.isDisabled(), 'LFO never routed to audio output');
    const inputProbe = await probe.locator('option').evaluateAll(options => options.find(option => /\bIN\b/.test(option.textContent))?.value);
    assert.ok(inputProbe);
    await probe.selectOption(inputProbe);
    assert.notDeepEqual(await playOnce(), first, 'IN and OUT listen to different signals');
    if (await stop.isEnabled()) await stop.click();
    assert.equal((await watch()).microphones, 0);
    assert.deepEqual(errors, []);
    assert.deepEqual(requests.slice(requestedOnLoad).filter(({url}) => !url.startsWith('blob:')), [], 'selected WAV stays local');
    console.log(JSON.stringify({route: target, width, first, dial: ['keyboard', 'mouse-drag', width < 400 ? 'touch-tap' : 'click'], microphones: 0, autoplay: false, importNetwork: 0}));
  } finally {
    await context.close();
  }
}
(async () => {
  const browser = await launchFactoryBrowser();
  try {
    if (studio) {
      // HTTP routes must return byte-exact pre-existing Studio and Monotron documents.
      const assertAsset = async (url, path) => {
        const response = await fetch(url);
        assert.equal(response.status, 200);
        assert.deepEqual(Buffer.from(await response.arrayBuffer()), fs.readFileSync(path));
      };
      await assertAsset(studio, 'web/circuit-studio.html');
      await assertAsset(poc00, 'web/monotron.html');
    }
    for (const width of [320, 1100]) await check(browser, width);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });

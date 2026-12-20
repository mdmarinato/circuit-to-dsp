const assert = require("node:assert/strict");

// Exercise the compiled player with a local oscillator instead of a real microphone.
module.exports = async function checkPlayer(browser, url) {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.setDefaultTimeout(6000);
  try {
    await page.goto(url + "/");
    const help = page.locator('[aria-controls="guide-start"]');
    await help.hover();
    assert.ok(await page.isVisible("#guide-start"));
    await page.keyboard.press("Escape");
    assert.ok(await page.isHidden("#guide-start"));
    await page.click("#jump-audit");
    assert.equal(await page.getAttribute("#parts-tab", "aria-selected"), "true");
    assert.equal(await page.locator("#svg .symbol").count(), 2);

    await page.addInitScript(() => {
      const create = AudioContext.prototype.createScriptProcessor;
      AudioContext.prototype.createScriptProcessor = function (...args) {
        const node = create.apply(this, args);
        queueMicrotask(() => node.addEventListener("audioprocess", event => {
          window.peak = Math.max(...event.outputBuffer.getChannelData(0).map(Math.abs));
        }));
        return node;
      };
      navigator.mediaDevices.getUserMedia = async () => {
        const ctx = new AudioContext({sampleRate:48000});
        const source = ctx.createOscillator();
        const sink = ctx.createMediaStreamDestination();
        source.connect(sink);
        source.start();
        window.track = sink.stream.getAudioTracks()[0];
        return sink.stream;
      };
    });
    await page.goto(url + "/references/poc-00");
    for (const width of [1366, 600, 375, 320]) {
      await page.setViewportSize({width, height:800});
      assert.ok(await page.evaluate(() => {
        const rects = selector => Array.from(document.querySelectorAll(selector), n => n.getBoundingClientRect());
        const labels = rects(".sec,.lab,.value");
        return document.documentElement.scrollWidth <= innerWidth && rects(".knob").length === 5 &&
          rects(".knob").every(k => labels.every(l =>
            k.right <= l.left || k.left >= l.right || k.bottom <= l.top || k.top >= l.bottom));
      }), "Knob clearance at " + width);
    }
    assert.ok(await page.evaluate(() => !window.track));
    await page.locator(".knob").first().press("End");
    assert.equal(await page.locator(".value").first().textContent(), "30.00 Hz");
    await page.click("#aux");
    await page.waitForFunction(() => document.querySelector("#peak").value > 0.01 && window.peak === 0);
    await page.click("#monitor");
    await page.waitForFunction(() => window.peak > 0.001);
    await page.click("#monitor");
    await page.waitForFunction(() => window.peak === 0 && window.track.readyState === "live");
    await page.press("#sw", "Home");
    assert.equal(await page.evaluate(() => window.track.readyState), "ended");
    await page.evaluate(() => {
      navigator.mediaDevices.getUserMedia = async () => { throw new DOMException("Denied","NotAllowedError"); };
    });
    await page.click("#aux");
    await page.waitForFunction(() => document.querySelector("#notice").textContent.includes("blocked"));
    assert.deepEqual(errors, []);
  } finally {
    await page.close();
  }
};

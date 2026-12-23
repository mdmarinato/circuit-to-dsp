/**
 * Local Chromium smoke for the generated Schmitt oscillator upload.
 * Run from the Circuit2DSP checkout after npm ci, with the Python app already started:
 * CHROMIUM_PATH=/.../chrome-headless-shell node /path/to/this.cjs \
 *   http://127.0.0.1:34790/studio /path/to/original-schmitt-oscillator.cir
 */
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const [url, source] = process.argv.slice(2);
assert.ok(url && source, "Pass the local Studio URL and original Schmitt .cir path");
assert.ok(["127.0.0.1", "localhost", "[::1]"].includes(new URL(url).hostname), "Loopback Studio only");
const runtime = process.env.PLAYWRIGHT_PACKAGE || "playwright";
const { chromium } = require(require.resolve(runtime, { paths: [process.cwd(), __dirname] }));
const hash = bytes => createHash("sha256").update(bytes).digest("hex");

function checkWav(bytes) {
  assert.equal(bytes.toString("ascii", 0, 4), "RIFF");
  assert.equal(bytes.toString("ascii", 8, 12), "WAVE");
  assert.equal(bytes.readUInt32LE(4) + 8, bytes.length);
  let format, pcm;
  for (let pos = 12; pos + 8 <= bytes.length; ) {
    const id = bytes.toString("ascii", pos, pos + 4);
    const size = bytes.readUInt32LE(pos + 4);
    const end = pos + 8 + size;
    assert.ok(end <= bytes.length, "WAV chunk is not truncated");
    if (id === "fmt ") {
      assert.ok(size >= 16);
      format = {
        encoding: bytes.readUInt16LE(pos + 8), channels: bytes.readUInt16LE(pos + 10),
        rate: bytes.readUInt32LE(pos + 12), bits: bytes.readUInt16LE(pos + 22),
      };
    }
    if (id === "data") pcm = bytes.subarray(pos + 8, end);
    pos = end + size % 2;
  }
  assert.deepEqual(format, { encoding: 1, channels: 1, rate: 48000, bits: 16 });
  assert.ok(pcm);
  assert.equal(pcm.length, format.rate * 2 * 2, "exactly two seconds of mono PCM16");
  let peak = 0, power = 0;
  for (let i = 0; i < pcm.length; i += 2) {
    const sample = pcm.readInt16LE(i) / 32768;
    peak = Math.max(peak, Math.abs(sample));
    power += sample * sample;
  }
  const rms = Math.sqrt(power / (pcm.length / 2));
  assert.ok(rms > .01 && peak < .99, "non-silent unclipped waveform");
  return { ...format, seconds: pcm.length / (2 * format.rate), peak, rms };
}

(async () => {
  const original = fs.readFileSync(source);
  const text = original.toString("utf8");
  const switchLine = /^S1\s+square\s+0\s+ramp\s+0\s+SCH\s+OFF\s*$/mi;
  assert.match(text, switchLine, "exact original Schmitt feedback line");
  const changed = Buffer.from(text.replace(switchLine, "S1 square 0 square 0 SCH OFF"), "utf8");
  assert.notDeepEqual(changed, original);
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
    args:["--autoplay-policy=no-user-gesture-required"] });
  try {
    const page = await browser.newPage({ acceptDownloads: true });
    page.setDefaultTimeout(12000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(url);
    const controls = {
      input: page.locator("#file"), panel: page.locator("#generated-synth"),
      audio: page.locator("#generated-synth-audio"), wav: page.locator("#generated-synth-wav"),
      c: page.locator("#generated-synth-c"), status: page.locator("#msg"),
    };
    await controls.input.setInputFiles({ name: path.basename(source), mimeType: "text/plain", buffer: original });
    await controls.panel.waitFor();
    await controls.audio.waitFor();
    await page.waitForFunction(() => {
      const audio = document.querySelector("#generated-synth-audio");
      return audio.readyState >= 1 && Number.isFinite(audio.duration);
    });
    assert.ok(Math.abs((await controls.audio.evaluate(audio => audio.duration)) - 2) < .001);

    assert.ok(await controls.audio.evaluate(audio=>audio.paused), "no autoplay");
    await controls.audio.evaluate(audio=>audio.play());
    await page.waitForFunction(()=>document.querySelector('#generated-synth-audio').currentTime>.05);

    const download = async (control, suffix) => {
      const pending = page.waitForEvent("download");
      await control.click();
      const file = await pending;
      assert.ok(file.suggestedFilename().toLowerCase().endsWith(suffix), file.suggestedFilename());
      const downloadPath = await file.path();
      return { bytes: fs.readFileSync(downloadPath), downloadPath, filename: file.suggestedFilename() };
    };
    const wav = await download(controls.wav, ".wav");
    const wave = checkWav(wav.bytes);
    const c = await download(controls.c, ".c");
    const recordDownload = await download(page.locator("#generated-synth-record"), ".json");
    const record = JSON.parse(recordDownload.bytes.toString());
    assert.equal(record.source_sha256,hash(original));
    assert.equal(record.c_sha256,hash(c.bytes));
    assert.equal(record.wav_sha256,hash(wav.bytes));
    const code = c.bytes.toString("ascii");
    assert.match(code, /\bschmitt_audio_init\s*\(/);
    assert.match(code, /\bschmitt_audio_next\s*\(/);
    execFileSync(process.env.CC || "cc",
      ["-std=c99", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", "-x", "c", c.downloadPath],
      { stdio: "pipe" });

    await controls.input.setInputFiles({ name: "changed-switch-control.cir", mimeType: "text/plain", buffer: changed });
    await page.waitForFunction(() =>
      /does not match|unsupported|(?:switch|schmitt|feedback).*(?:requires|expected|reject|invalid|unverified)/i
      .test(document.querySelector("#msg").textContent));
    await controls.panel.waitFor({ state: "hidden" });
    assert.ok(await controls.audio.isHidden() && await controls.wav.isHidden() && await controls.c.isHidden());
    assert.ok(await controls.audio.evaluate(el => !el || el.paused),
      "the rejected upload must not leave the old generated audio playing");
    const rejection = await controls.status.textContent();
    assert.doesNotMatch(rejection, /(?:generating|analyzing|uploading)\b/i);

    // A fresh correct upload must work after rejecting the modified circuit.
    await controls.input.setInputFiles({ name: "original-again.cir", mimeType: "text/plain", buffer: original });
    await controls.panel.waitFor();
    const again = await download(controls.wav, ".wav");
    assert.deepEqual(again.bytes, wav.bytes);
    const pattern = "**/circuit-graph";
    await page.route(pattern,async route=>{
      const response=await route.fetch();
      const model=await response.json();
      model.wav_sha256="0".repeat(64);
      await route.fulfill({response,json:model});
    });
    await controls.input.setInputFiles({ name: "tampered-paired-result.cir", mimeType: "text/plain", buffer: original });
    await controls.status.getByText(/did not match their conversion record/i).waitFor();
    assert.ok(await controls.panel.isHidden());
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({
      browser: browser.version(), source_sha256: hash(original), wave,
      wav_sha256: hash(wav.bytes), c_sha256: hash(c.bytes), rejection,
    }, null, 2));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });

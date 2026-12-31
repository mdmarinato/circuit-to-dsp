const assert = require("node:assert/strict");
const fs = require("node:fs");
const { createHash } = require("node:crypto");
const { chromium } = require("playwright");

const { url, divider, broken, spice, rotated_pdf, open_path_pdf, scan_pdf, mixed_pdf, raster_reports, raster_vult, image_uploads, image_selection } = JSON.parse(fs.readFileSync(0, "utf8"));
const rate = 48000;
const fixture = fs.readFileSync("examples/vector_rc.pdf");

function replacePdfToken(pdf, before, after) {
  const original = pdf.toString("latin1");
  assert.equal(original.split(before).length, 2);
  assert.equal(before.length, after.length);
  return Buffer.from(original.replace(before, after), "latin1");
}

function response(impulse, frequency) {
  let real = 0;
  let imaginary = 0;
  for (const [index, sample] of impulse.entries()) {
    const angle = 2 * Math.PI * frequency * index / rate;
    real += sample * Math.cos(angle);
    imaginary -= sample * Math.sin(angle);
  }
  return [20 * Math.log10(Math.hypot(real, imaginary)),
    180 * Math.atan2(imaginary, real) / Math.PI];
}

// A coherent 10 ms window keeps the intended harmonics in discrete FFT bins.
// Measure energy outside those bins, and guard against simply reducing gain.
async function checkToneAliasing(page) {
  for (const wave of ["saw", "square"]) {
    const samples = await page.evaluate(wave => {
      const next = makeVoice({wave, pitch:3100, amplitude:1,
        model:{init:()=>null, sample:(_,input)=>input}});
      return [Array.from({length:480}, next), Array.from(stimulus(wave,3100).slice(0,480), x=>4*x)];
    }, wave);
    const raw = Array.from({length:480}, (_, i) => {
      const phase = i * 31 % 480 / 480;
      return wave === "saw" ? 2*phase-1 : phase < .5 ? 1 : -1;
    });
    function power(signal) {
      let residual = signal.reduce((sum,x)=>sum+x*x,0) / signal.length;
      let fundamental;
      for (let hz=3100; hz<rate/2; hz+=wave==="square" ? 6200 : 3100) {
        const amplitude = 2*10**(response(signal,hz)[0]/20)/signal.length;
        if (hz===3100) fundamental=amplitude;
        residual -= amplitude**2 / 2;
      }
      return {residual, fundamental};
    }
    const baseline = power(raw);
    const filtered = power(samples[0]);
    const reduction = 10*Math.log10(baseline.residual/filtered.residual);
    console.log(wave, "alias reduction (dB)", reduction.toFixed(2));
    assert.ok(reduction > 6);
    assert.ok(Math.abs(filtered.fundamental/baseline.fundamental - 1) < .02);
    samples[0].forEach((x,i)=>assert.ok(Math.abs(x-samples[1][i]) < 1/8192));
  }
}

async function checkBmcProbeExport(browser,url) {
  const page=await browser.newPage();
  const os=require("node:os"), path=require("node:path"), {execFileSync}=require("node:child_process");
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),"c2d-probe-"));
  try {
    await page.goto(url+"/");
    await page.click("#pre");
    await page.locator('[data-id="bmc011"]').press("Enter");
    await page.waitForFunction(()=>liveSession?.mode==="module");
    const nominal=await page.locator("#reference-source").textContent();
    assert.equal(nominal,fs.readFileSync("web/references/bmc011_wave_animator.vult","utf8"));
    await page.getByRole("slider",{name:"Pot B",exact:true}).press("Home");
    for (const [i,suffix] of ["lfo_a","lfo_b","lfo_c","in"].entries()) {
      await page.selectOption("#osc-output",{index:i+1});
      const pending=page.waitForEvent("download");
      await page.click("#export");
      const downloaded=await pending;
      const name=`bmc011_wave_animator_${suffix}.vult`;
      assert.equal(downloaded.suggestedFilename(),name);
      const source=path.join(temp,name);
      fs.copyFileSync(await downloaded.path(),source);
      const code=execFileSync("node_modules/.bin/vultc",["-jscode","-samplerate","48000",source],{encoding:"utf8"});
      const kernel={abs:Math.abs,real:Number};
      new Function(code).call(kernel);
      const processKey=`Bmc011_wave_animator_${suffix}_process`;
      const state=kernel[processKey+"_init"]?.();
      const process=kernel[processKey].bind(kernel);
      const {input,measured}=await page.evaluate(()=>{
        const next=makeVoice(liveSession), dt=liveSession.pitch/48000;
        let phase=0;
        const input=Array.from({length:480},()=>{
          const v=studioTone(liveSession.wave,phase,dt)*liveSession.amplitude;
          phase=(phase+dt)%1;
          return v;
        });
        return {input,measured:Array.from({length:480},next)};
      });
      const error=Math.max(...measured.map((v,i)=>Math.abs(v-(state===undefined
        ?process(input[i]):process(state,input[i])))));
      assert.ok(error<1e-12,"Downloaded "+suffix+" must match the live probe, error "+error);
    }
  } finally {
    fs.rmSync(temp,{recursive:true,force:true});
    await page.close();
  }
}

async function studioResponse(page, netlist, kernel) {
  return page.evaluate(({ netlist, kernel, rate }) => {
    fs = rate;
    parse(netlist);
    build();
    const graph = C.map(c => [c.n, nodes[c.a], nodes[c.b], c.v]);
    const impulse = Array.from({ length: 4096 }, (_, index) => step(Number(index === 0)));
    if (!kernel) return { graph, impulse };
    const compiled = {};
    new Function(kernel).call(compiled);
    const state = compiled.Circuit_filter_sample_init();
    const vult = impulse.map((_, index) => compiled.Circuit_filter_sample(state, Number(index === 0), 1));
    return { graph, impulse, vult };
  }, { netlist, kernel, rate });
}

// Serve the standalone page on a static path. The test must not contact a CDN.
async function checkStandaloneImports(browser) {
  const page = await browser.newPage();
  const requests = [];
  try {
    await page.route("**/*", route => {
      const request = route.request();
      const target = new URL(request.url());
      if (target.origin === new URL(url).origin && request.method() === "GET") {
        if (target.pathname.endsWith("/circuit-studio.html"))
          return route.fulfill({path: "web/circuit-studio.html"});
        return route.continue();
      }
      requests.push(target.href);
      return route.fulfill({
        contentType: "text/javascript",
        headers: {"Access-Control-Allow-Origin": "*"},
        body: "globalThis.unverifiedReader = true",
      });
    });
    // Exercise the standalone playback path without a microphone or AudioWorklet.
    await page.addInitScript(() => Object.defineProperty(BaseAudioContext.prototype, "audioWorklet", {value: undefined}));
    await page.goto(url + "/circuit-studio.html");
    await page.click("#perform");
    await page.click("#music-start");
    await page.waitForFunction(() => document.querySelector("#music").dataset.engine === "fallback");
    await page.click("#music-record", {timeout: 5000});
    const beat = await page.locator(".beat-meter .beat").elementHandle({timeout: 5000});
    await page.waitForFunction(first => !first.classList.contains("beat"), beat, {timeout: 5000});
    await page.click("#music-stop");
    assert.ok(await page.isEnabled("#music-save"), "Standalone groove should produce a take");
    await page.click("#music-close");
    assert.match(await page.locator("#import-privacy").textContent(), /in your browser/);
    await page.setInputFiles("#file", "examples/loaded_rc.cir");
    await page.locator('#import-status[data-state="recognized"]').waitFor();
    assert.deepEqual(requests, []);
    await page.setInputFiles("#file", "examples/loaded_rc_multipage.pdf");
    await page.locator('#import-status[data-state="failed"]').waitFor();
    assert.match(await page.locator("#import-status").textContent(), /verify the PDF reader/);
    assert.equal(await page.evaluate(() => globalThis.unverifiedReader), undefined);
    assert.ok(requests.some(link => link.endsWith("/pdf.min.mjs")));
  } finally {
    await page.close();
  }
}

async function checkRunSelectionRecovery(browser) {
  const page = await browser.newPage();
  try {
    await page.goto(url + "/");
    await page.click("#pre");
    await page.locator('[data-id="rc-low-pass"]').press("Enter");
    for (let i=0;i<3;i++) await page.click("#capture");
    await page.selectOption("#probe-node", {label:"IN"});
    await page.click("#capture");
    const select = (id, checked=true) => page.getByLabel("Select run "+id).setChecked(checked);
    async function saveComparison() {
      const pending = page.waitForEvent("download");
      await page.click("#save-comparison");
      return JSON.parse(fs.readFileSync(await (await pending).path(),"utf8"));
    }
    await page.click("#history-tab");
    await select(1);
    await select(2);
    await page.click("#compare-runs");
    await page.locator("#match").check();
    const original = await saveComparison();
    assert.deepEqual(original.run_ids,[1,2]);
    await page.click("#history-tab");
    await select(2,false);
    await select(4);
    await page.click("#compare-runs");
    assert.equal(await page.getAttribute("#history-tab","aria-selected"),"true");
    assert.match(await page.innerText("#history-comparison-status"), /#1 and #4 differ in: probe.*previous A\/B/);
    await page.click("#compare-tab");
    assert.equal(await page.locator("#match").isChecked(),true);
    assert.deepEqual(await saveComparison(),original);
    await page.click("#history-tab");
    await select(4,false);
    await select(3);
    await page.click("#compare-runs");
    assert.deepEqual((await saveComparison()).run_ids,[1,3]);
  } finally {
    await page.close();
  }
}

async function auditMobileAccessibility(browser) {
  const page = await browser.newPage({
    viewport: {width: 320, height: 800}, hasTouch: true, isMobile: true,
    reducedMotion: "reduce",
  });
  try {
    await page.goto(url + "/");
    await page.addScriptTag({path: process.env.AXE_CORE || require.resolve("axe-core/axe.min.js")});
    async function check(state) {
      const findings = await page.evaluate(async () => ({
        overflow: document.documentElement.scrollWidth > innerWidth,
        violations: (await axe.run({
          runOnly: {type:"tag", values:["wcag2a","wcag2aa","wcag21aa","wcag22aa"]},
        })).violations.map(({id, nodes}) => ({id, targets:nodes.map(node=>node.target)})),
      }));
      assert.deepEqual(findings, {overflow:false,violations:[]}, state);
      console.log("axe at 320px:", state);
    }
    await check("initial Studio");
    const notice = "Studio sends circuit files to this server";
    for (const control of ["#convert-file", "#import-library", "#pick-another-file"]) {
      assert.ok((await page.locator(control).getAttribute("title")).includes(notice));
      assert.equal(await page.locator(control).getAttribute("aria-describedby"), "import-privacy");
    }
    assert.ok((await page.locator("#drop-hint").textContent()).includes(notice));
    await page.click("#perform");
    await page.selectOption("#music-mode","keys");
    await check("mobile piano");
    await page.selectOption("#music-mode","riff");
    await page.locator("#music-effects summary").press("Enter");
    await check("groove and effects");
    await page.click("#music-close");
    await page.click("#compare-tab");
    await page.click("#prepare");
    await check("active comparison");
    await page.click("#measure-tab");
    await page.locator("#file").setInputFiles("fixtures/raster/high_pass_open_scan.pdf");
    await page.getByRole("button",{name:"Open Manual review"}).press("Enter");
    await check("manual review");
    await page.locator("#inspect-upload").press("Enter");
    await page.locator("#inspection-body").waitFor();
    await check("schematic inspection");
    await page.locator("#drawing-editor summary").press("Enter");
    await page.click("#edit-add");
    await check("terminal corrections");
    await page.click("#edit-undo");
    await page.locator("#close-inspection").press("Enter");
    assert.equal(await page.evaluate(()=>document.activeElement.id),"inspect-upload");
    if (divider) {
      async function reviewPhoto(data) {
        await page.locator("#file").setInputFiles({
          name:"divider.png", mimeType:"image/png", buffer:Buffer.from(data,"base64"),
        });
        await page.locator("#inspect-upload").waitFor();
        await page.locator("#inspect-upload").press("Enter");
        await page.locator("#ac-review summary").waitFor();
        await page.locator("#ac-review summary").press("Enter");
      }
      await reviewPhoto(divider);
      assert.match(await page.locator("#ac-help").textContent(), /IN W1 · ground W2 · OUT W3/);
      assert.equal(await page.locator("#ac-drive").inputValue(), "");
      assert.equal(await page.locator("#ac-out").inputValue(), "");
      await check("AC review");
      await page.selectOption("#ac-drive","W1");
      await page.selectOption("#ac-out","W3");
      await page.fill("#ac-hz","1000");
      await page.fill("#ac-phase","0");
      for (const [index,value] of ["1","100","100"].entries())
        await page.fill("#ac-value-"+(index+1),value);
      assert.equal(await page.locator("#ac-form").evaluate(form=>form.checkValidity()),false);
      await page.locator("#ac-confirm").press("Space");
      const posted=page.waitForRequest(request=>request.url().endsWith("/schematic-ac"));
      await page.locator("#ac-run").press("Enter");
      const headers=(await posted).headers();
      assert.match(headers["content-type"],/^application\/octet-stream; review-bytes=\d+$/);
      assert.equal(headers["x-review-bytes"],undefined);
      await page.locator("#ac-vult").waitFor();
      await check("validated AC response");
      assert.equal(await page.inputValue("#ac-frequency"),"3");
      await page.selectOption("#ac-frequency","6");
      assert.deepEqual(await page.locator("#ac-rows td").allTextContents(),["-6.02","0.00"]);
      assert.equal(await page.isVisible("#ac-vult"),true);
      async function saveFile(selector) {
        const download=page.waitForEvent("download");
        await page.locator(selector).press("Enter");
        return fs.readFileSync(await (await download).path(),"utf8");
      }
      assert.match(await saveFile("#ac-vult"),/fun filter_sample/);
      const result=JSON.parse(await saveFile("#ac-save"));
      assert.deepEqual(result.output_volts,[0.5,0]);
      assert.equal(result.review.ground,"W2");
      assert.equal(result.analog_hz.length,7);
      assert.equal(result.review.sha256,createHash("sha256").update(Buffer.from(divider,"base64")).digest("hex"));
      async function refused(review, headers) {
        const packet=Buffer.from(JSON.stringify(review));
        const response=await page.request.post(url+"/schematic-ac",{
          headers:headers ?? {"X-Review-Bytes":String(packet.length)},
          data:Buffer.concat([packet,Buffer.from(divider,"base64")]),
        });
        assert.equal(response.status(),422);
        assert.doesNotMatch(await response.text(),/fun filter_sample/);
      }
      const bytes=Buffer.byteLength(JSON.stringify(result.review));
      const mime="application/octet-stream; review-bytes="+bytes;
      await refused(result.review,{"Content-Type":mime,"X-Review-Bytes":String(bytes)});
      await refused(result.review,{"Content-Type":mime+"; review-bytes=1"});
      await refused(result.review,{"Content-Type":"application/octet-stream; review-bytes=0"});
      await refused({...result.review,confirmed:false});
      await refused({...result.review,sha256:"different"});
      const stale=structuredClone(result.review);
      stale.parts["1"].pins.reverse();
      await refused(stale);
      assert.equal(await page.isVisible("#ac-play"),true);
      await page.fill("#ac-value-2","200");
      assert.equal(await page.isVisible("#ac-play"),false);
      assert.equal(await page.isChecked("#ac-confirm"),false);
      assert.equal(await page.isVisible("#ac-vult"),false);
      assert.equal(await page.isVisible("#ac-save"),false);
      assert.equal(await page.isVisible("#ac-probes"),false);
      await page.fill("#ac-value-2","100");
      await page.locator("#ac-confirm").press("Space");
      await page.locator("#ac-run").press("Enter");
      await page.locator("#ac-play").waitFor({state:"visible",timeout:65000});
      await page.locator("#ac-play").press("Enter");
      await page.locator("#music").waitFor();
      assert.match(await page.innerText("#current"),/Reviewed AC/);
      assert.ok(Math.abs(await page.evaluate(()=>simulate(currentNetlist(),[1])[0])-.5)<1e-8);
      await page.click("#music-close");
      await reviewPhoto(broken);
      assert.equal(await page.isVisible("#ac-form"),false);
      await page.locator("#close-inspection").press("Enter");
    }
    if (raster_reports) {
      const report = structuredClone(raster_reports.high_pass_scan);
      delete report.draft_review;
      const field = report.components.find(part => part.kind === "C").fields.value;
      field.candidate = null;
      field.readings.push(...field.readings, ...["100n", "100m"].map(candidate =>
        ({...field.readings[0], candidate, raw:candidate})));
      await page.locator("#file").setInputFiles("fixtures/raster/high_pass_scan.pdf");
      await page.getByRole("button", {name:"Open Manual review"}).press("Enter");
      await page.locator("#proposal-file").setInputFiles({
        name: "pending-label.json", mimeType: "application/json",
        buffer: Buffer.from(JSON.stringify(report)),
      });
      await page.getByRole("button", {name:"Go to next label"}).waitFor();
      await page.locator("#proposal-fields small").getByText(/Check the decimal point and unit/).waitFor();
      const summary = page.locator("#proposal-evidence summary").getByText("C1 value · Review needed");
      await summary.press("Enter");
      const group = summary.locator("..");
      assert.equal(await group.getByRole("button", {name:/Inspect crop/}).count(),
        new Set(field.readings.map(item => item.box.join(","))).size);
      await check("scan with unresolved value");
    }
    await page.click("#pre");
    await page.getByRole("button",{name:/Wave Animator/}).click();
    await page.locator("#reference-result").waitFor();
    await page.getByRole("button",{name:"View validation →"}).press("Enter");
    await page.getByRole("heading",{name:"Circuit record"}).waitFor();
    await check("BMC011 record");
    await page.click("#pre");
    assert.ok(await page.locator("#import-privacy").isVisible());
    await check("circuit library");
    await page.locator('[data-id="relaxation-oscillator"]').press("Enter");
    await page.locator("#osc-probe").waitFor();
    await page.getByRole("button",{name:"View validation →"}).press("Enter");
    await page.waitForSelector("#trace-checks");
    await check("oscillator outputs");
    await page.click("#pre");
    await page.locator('[data-id="variable-rc"]').press("Enter");
    await page.locator("#load-contact").press("Space");
    await page.locator("#capacitor-contact").press("End");
    await check("switched RC ladder");
    const graphRoute = "**/circuit-graph";
    let resumeImport;
    const proceedImport = new Promise(resolve => { resumeImport = resolve; });
    const delayImport = async route => {
      await proceedImport;
      await route.continue().catch(() => {});
    };
    await page.route(graphRoute, delayImport);
    try {
      await Promise.all([page.waitForRequest(graphRoute),
        page.setInputFiles("#file", "examples/bridge_rc.cir")]);
      await page.locator("#cancel-upload").waitFor();
      await page.selectOption("#capacitor-contact", "C2");
      assert.match(await page.innerText("#contact-state"), /^C2 connected/);
      assert.equal(await page.getAttribute("#import-status", "data-state"), "canceled");
      assert.match(await page.innerText("#import-file"), /^bridge_rc.cir /);
    } finally {
      resumeImport();
      await page.unroute(graphRoute, delayImport);
    }
    await page.getByRole("button", {name:"Retry file"}).click();
    await page.locator("#msg").getByText(/Vult export available/).waitFor();
    await check("uploaded passive network");
    await page.click("#pre");
    await page.click('[data-id="diode-clipper"]');
    await page.waitForFunction(()=>analysis?.dc_transfer?.length===201);
    await check("diode transfer");
  } finally {
    await page.close();
  }
}

async function main() {
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH || "/usr/bin/chromium",
  });
  try {
    await require("./check_player.cjs")(browser, url);
    await require("./check_music.cjs")(browser,url);
    await checkBmcProbeExport(browser,url);
    await checkStandaloneImports(browser);
    await auditMobileAccessibility(browser);
    await checkRunSelectionRecovery(browser);
    const page = await browser.newPage();
    await page.route("**/*", route => {
      const requestUrl = new URL(route.request().url());
      return requestUrl.origin === new URL(url).origin ? route.continue() : route.abort();
    });
    page.setDefaultTimeout(10000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(url + "/");
    await checkToneAliasing(page);
    await page.locator("#current").getByText("RC low-pass").waitFor();
    await page.setViewportSize({ width: 320, height: 800 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const probePicker = page.getByRole("combobox", { name: "Listening probe" });
    await probePicker.press("Home");
    assert.equal(await page.locator("#pn").textContent(), await probePicker.locator("option:checked").textContent());
    assert.equal(await page.evaluate(() => document.activeElement.id), "probe-node");
    const diagram = page.getByRole("group", {name: "Live circuit visualization"});
    await diagram.getByRole("button", {pressed: true}).press("ArrowRight");
    const focusedNode = diagram.locator('[role="button"]:focus');
    const nodeLabel = await focusedNode.getAttribute("aria-label");
    await focusedNode.press("Space");
    assert.equal(await focusedNode.getAttribute("aria-pressed"), "true");
    assert.equal(nodeLabel, "Listen at node " + await probePicker.locator("option:checked").textContent());
    await page.setViewportSize({ width: 1280, height: 720 });
    const equationsTab = page.getByRole("tab", { name: "Equations" });
    await equationsTab.click();
    await equationsTab.press("ArrowRight");
    const netlistTab = page.getByRole("tab", { name: "Netlist", selected: true });
    assert.equal(await netlistTab.getAttribute("tabindex"), "0");
    assert.equal(await equationsTab.getAttribute("tabindex"), "-1");
    await page.getByRole("tabpanel", { name: "Netlist" }).getByRole("textbox").waitFor();
    await netlistTab.press("ArrowLeft");
    assert.equal(await equationsTab.getAttribute("aria-selected"), "true");

    assert.equal(await page.locator("#parts tr").count(), 2);
    await page.locator("#capture").click();
    assert.equal(await page.locator("#runs tr").count(), 1);
    await page.click("#history-tab");
    const logDownload = page.waitForEvent("download");
    await page.locator("#save-log").click();
    const log = JSON.parse(fs.readFileSync(await (await logDownload).path(), "utf8"));
    assert.equal(log.schema_version, 2);
    assert.equal(log.runs.length, 1);
    const [snapshot] = log.runs;
    assert.equal(snapshot.independent_comparison, "not_run");
    assert.equal(snapshot.probe, await page.locator("#pn").textContent());
    assert.equal(snapshot.samples, 4096);
    assert.equal(snapshot.sample_rate_hz, 48000);
    assert.ok(snapshot.peak_v >= snapshot.rms_v && snapshot.rms_v > 0);
    assert.equal(snapshot.components.length, 2);
    assert.match(snapshot.netlist, /R1/i);

    const originalNetlist = await page.locator("#net").inputValue();
    const graphRoute = "**/circuit-graph";
    let finishRequest;
    const pendingRequest = new Promise(resolve => { finishRequest = resolve; });
    await page.route(graphRoute, async route => {
      await pendingRequest;
      await route.abort().catch(() => {});
    });
    const requested = page.waitForRequest(request => request.url().endsWith("/circuit-graph"));
    try {
      await page.locator("#file").setInputFiles("examples/vector_rc.pdf");
      await requested;
      await page.getByRole("heading", {name: "Analyzing file"}).waitFor();
      await page.getByRole("progressbar", {name: "Analyzing circuit"}).waitFor();
      assert.match(await page.locator("#import-file").textContent(), /vector_rc\.pdf/);
      await page.getByRole("button", { name: "Cancel upload" }).press("Enter");
      await page.getByRole("status").filter({ hasText: "Upload canceled." }).waitFor();
      assert.equal(await page.locator("#net").inputValue(), originalNetlist);
      assert.equal(await page.evaluate(() => document.activeElement.id), "convert-file");
    } finally {
      finishRequest();
      await page.unroute(graphRoute);
    }
    await page.locator("#file").setInputFiles({
      name: "oversize.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.alloc(10 * 1024 * 1024 + 1),
    });
    await page.getByRole("status").filter({ hasText: "Choose a file of up to 10 MB" }).waitFor();
    assert.equal(await page.locator("#net").inputValue(), originalNetlist);
    await page.locator("#file").setInputFiles({
      name: "archive.zip",
      mimeType: "application/zip",
      buffer: Buffer.from("not a circuit"),
    });
    await page.locator('#import-status[data-state="unsupported"]').waitFor();
    const unsupportedFile = page.getByRole("status").filter({hasText: /Choose a PDF,.*KiCad XML, LTspice ASC or netlist text file/});
    await unsupportedFile.waitFor();
    assert.match(await page.locator("#msg").textContent(), /previous circuit remains active/i);
    await page.getByRole("button", {name: "Choose another file"}).waitFor();
    assert.equal(await page.locator("#net").inputValue(), originalNetlist);
    await page.click("#pre");
    await page.fill("#search","Barton");
    // The expanded source catalogue now exposes seven Barton entries.
    // Assert their exact identities, the multiple-result announcement, and
    // that Enter does not silently select a circuit from ambiguous results.
    const bartonIds = await page.locator("#entries button").evaluateAll(items => items.map(item => item.dataset.id));
    assert.deepEqual([...bartonIds].sort(), [
      "bmc011", "bmc037-follower", "bmc067-inverter", "bmc068-negative",
      "bmc068-positive", "bmc074-negative", "bmc074-positive"
    ]);
    assert.equal(await page.locator("#library-search-status").innerText(), "7 circuit results.");
    await page.keyboard.press("Enter");
    assert.ok(await page.locator("#library").evaluate(el => el.open));
    await page.getByRole("button",{name:/Wave Animator/}).click();
    await page.locator("#reference-result").waitFor({ state: "visible" });
    assert.equal(await page.locator("#bench #circuit-name").textContent(), "BMC011 Wave Animator");
    assert.equal(await page.locator("#overview-tab").getAttribute("aria-selected"), "true");
    assert.ok(await page.locator("#live-circuit").isHidden());
    assert.match(await page.locator("#reference-status").textContent(), /Test reference/);
    assert.equal(await page.locator("#reference-site").getAttribute("href"),
      "https://www.bartonmusicalcircuits.com/saw/index.html");
    assert.equal(await page.locator("#reference-photo").getAttribute("href"),
      "https://www.bartonmusicalcircuits.com/saw/pic.jpg");
    assert.equal(await page.locator("#reference-demos a").count(), 3);
    await page.waitForFunction(() => document.querySelector("#reference-result audio").duration === 4);
    await page.click("#inspect-checks");
    const card = page.locator("#reference-card");
    await card.getByText(/18 nominal color-scan cases passed/).waitFor();
    await card.getByText("Paired physical audio pending.", {exact:true}).waitFor();
    const cardDownload = page.waitForEvent("download");
    await card.getByRole("button", {name:"Download record JSON"}).click();
    const cardData = JSON.parse(fs.readFileSync(await (await cardDownload).path(), "utf8"));
    assert.equal(cardData.id, "bmc011");
    assert.equal(cardData.hardware.status, "pending");
    for (const [field, element] of [["netlist_sha256", "#reference-netlist"], ["vult_sha256", "#reference-source"]]) {
      const content = await page.locator(element).textContent();
      assert.equal(cardData[field], createHash("sha256").update(content).digest("hex"));
    }

    await page.click("#pre");
    await page.locator("#entries button").filter({hasText:"RC low-pass"}).click();
    await page.click("#validation-tab");
    await page.click("#verify");
    await page.waitForFunction(()=>validation?.points?.length===5);
    assert.equal(await page.evaluate(()=>validation.fidelity),"Passed");
    await page.click("#compare-tab");
    for(const mode of ["io","vult","spice"]){
      await page.selectOption("#mode",mode);
      await page.click("#prepare");
      await page.waitForFunction(()=>comparisonEvidence!==null);
      const diff=await page.evaluate(()=>comparisonEvidence.difference_rms);
      assert.ok(mode==="io"?diff>.01:diff<1e-6,mode+" difference "+diff);
    }
    await page.evaluate(() => {
      const start = AudioBufferSourceNode.prototype.start;
      window.comparisonStarts = [];
      AudioBufferSourceNode.prototype.start = function(when) {
        window.comparisonStarts.push(when);
        return start.call(this, when);
      };
    });
    for(const name of ["Listen A","Listen B","Difference"]){
      const button = page.getByRole("button",{name,exact:true});
      await button.click();
      await page.getByRole("button",{name,exact:true,pressed:true}).waitFor();
    }
    const starts = await page.evaluate(() => window.comparisonStarts);
    assert.equal(starts.length,3);
    assert.equal(new Set(starts).size,1);
    await page.click("#stop");
    await page.selectOption("#mode","hardware");
    const pendingWav=page.waitForEvent("download");
    await page.click("#stimulus");
    const wav=fs.readFileSync(await (await pendingWav).path());
    assert.equal(wav.readUInt32LE(24),48000);
    await page.setInputFiles("#recording",{name:"loopback.wav",mimeType:"audio/wav",buffer:wav});
    await page.waitForFunction(()=>comparisonEvidence?.mode==="hardware");
    assert.ok(await page.evaluate(()=>comparisonEvidence.peak_error >= comparisonEvidence.difference_rms));
    assert.ok(await page.locator("#save-comparison").isVisible());
    assert.equal(await page.evaluate(()=>comparisonEvidence.status),"review");
    const plainRecordingRms = await page.evaluate(()=>comparisonEvidence.rms_a);
    const junk = Buffer.alloc(12); // 3-byte metadata plus the RIFF word pad.
    junk.write("JUNK");
    junk.writeUInt32LE(3,4);
    junk.write("odd",8);
    const withMetadata = Buffer.concat([wav.subarray(0,12),junk,wav.subarray(12)]);
    withMetadata.writeUInt32LE(withMetadata.length-8,4);
    await page.setInputFiles("#recording",{name:"with-junk.wav",mimeType:"audio/wav",buffer:withMetadata});
    await page.waitForFunction(()=>comparisonEvidence?.file==="with-junk.wav");
    assert.deepEqual(await page.evaluate(()=>[comparisonEvidence.samples, comparisonEvidence.rms_a,
      comparisonEvidence.status]),[96000, plainRecordingRms, "review"]);
    await page.setInputFiles("#recording",{name:"truncated.wav",mimeType:"audio/wav",
      buffer:withMetadata.subarray(0,-1)});
    await page.waitForFunction(()=>document.querySelector("#comparison-result").textContent==="Invalid WAV chunk layout.");
    assert.equal(await page.evaluate(()=>comparisonEvidence),null);
    await page.setInputFiles("#recording",{name:"loopback.wav",mimeType:"audio/wav",buffer:wav});
    await page.waitForFunction(()=>comparisonEvidence?.file==="loopback.wav");
    await page.click("#capture");
    await page.locator('#ctl input[data-n="R1"]').press("End");
    await page.waitForFunction(()=>!dirty && !document.querySelector("#capture").disabled);
    assert.equal(await page.evaluate(()=>validation),null);
    assert.ok(await page.locator('#mode option[value="spice"]').evaluate(option=>option.disabled));
    await page.selectOption("#mode","edit");
    await page.click("#prepare");
    assert.ok(await page.evaluate(()=>comparisonEvidence.difference_rms>.01));
    await page.click("#capture");
    await page.click("#history-tab");
    await page.getByLabel("Select run 2").check();
    await page.getByLabel("Select run 3").check();
    await page.click("#compare-runs");
    await page.waitForFunction(()=>comparisonEvidence?.mode==="runs");
    const comparisonWait=page.waitForEvent("download");
    await page.click("#save-comparison");
    const comparisonBytes=fs.readFileSync(await (await comparisonWait).path());
    const comparison=JSON.parse(comparisonBytes);
    const originalWave=await page.inputValue("#wave");
    const pitch=page.locator("#freq");
    for (const change of [
      () => page.selectOption("#probe-node",{label:"IN"}),
      () => page.selectOption("#wave",originalWave==="square"?"sine":"square"),
      () => pitch.press("ArrowRight"),
    ]) {
      await change();
      assert.equal(await page.inputValue("#mode"),"runs");
      const pending=page.waitForEvent("download");
      await page.click("#save-comparison");
      assert.deepEqual(fs.readFileSync(await (await pending).path()),comparisonBytes);
    }
    await pitch.press("ArrowLeft");
    await page.selectOption("#probe-node",{label:"OUT"});
    await page.selectOption("#wave",originalWave);
    await page.waitForFunction(()=>measurement !== null);
    const reportWait=page.waitForEvent("download");
    await page.click("#report");
    const report=JSON.parse(fs.readFileSync(await (await reportWait).path()));
    assert.deepEqual(report.current.comparison,comparison);
    assert.deepEqual(comparison.run_ids,[2,3]);
    const expectedRuns=report.runs.slice(1,3).map(({id,circuit,netlist,probe,sample_rate_hz})=>
      ({id,circuit,netlist,probe,sample_rate_hz}));
    assert.notEqual(expectedRuns[0].netlist,expectedRuns[1].netlist);
    assert.deepEqual(comparison.run_snapshots,expectedRuns);
    assert.equal(comparison.circuit,expectedRuns[0].circuit);
    assert.equal(comparison.netlist,expectedRuns[0].netlist);
    assert.equal(report.runs[1].validation.fidelity,"Passed");
    assert.equal(report.runs[2].validation,null);
    assert.ok(report.runs[1].analysis.minus_3db_hz[0]>150);
    await page.selectOption("#mode","io");
    await page.click("#prepare");
    await page.locator("#save-comparison").waitFor();
    await pitch.press("ArrowRight");
    assert.ok(await page.locator("#save-comparison").isHidden());
    await pitch.press("ArrowLeft");
    await page.click("#history-tab");
    const pendingCSV=page.waitForEvent("download");
    await page.click("#csv");
    assert.equal(fs.readFileSync(await (await pendingCSV).path(),"utf8").split("\r\n").length,4);
    await page.locator("#reference-result").waitFor({ state: "hidden" });
    // Every available SPICE baseline must agree with both independent implementations.
    const referenceNames = await page.evaluate(()=>library.filter(i=>i.ac).map(i=>i.name));
    assert.ok(referenceNames.length>=9);
    for (const name of referenceNames) {
      const result = await page.evaluate(async name=>{
        if (name==='Monotron Delay') openMonotronBranch();
        else await openEntry(library.find(item=>item.name===name));
        await $('#verify').onclick();
        return validation;
      },name);
      assert.equal(result.points.length,5,name);
      assert.equal(result.fidelity,"Passed",name);
    }
    // A deliberately perturbed AC reference must fail, including in exported evidence.
    assert.equal(await page.evaluate(async()=>{
      const row=matched.ac[0], saved=row[2];
      try {
        row[2]+=1;
        await $('#verify').onclick();
        return validation.fidelity;
      } finally { row[2]=saved; }
    }),"Failed");
    for (const id of ["rc-ladder", "variable-rc"]) {
      await page.click("#pre");
      await page.click('[data-id="' + id + '"]');
      await page.click("#validation-tab");
      const positions = new Set();
      for (const capacitor of ["C2","C3"]) {
        await page.selectOption("#capacitor-contact", capacitor);
        for (const loaded of [true,false]) {
          if (await page.getAttribute("#load-contact","aria-pressed") !== String(loaded))
            await page.locator("#load-contact").press("Space");
          const netlist = await page.inputValue("#net");
          assert.ok(netlist.includes(capacitor+" out 0 "));
          assert.equal(netlist.includes("RLOAD out 0"), loaded);
          await page.click("#verify");
          await page.waitForFunction(() => validation !== null);
          const result = await page.evaluate(() => validation);
          assert.equal(result.fidelity,"Passed",result.detail);
          assert.equal(result.points.length,5);
          positions.add(result.matched_reference);
        }
      }
      assert.equal(positions.size,4);
    }
    await page.click("#pre");
    await page.fill("#search","variable-rc");
    await page.locator("#entries button").click();
    await page.click("#validation-tab");
    for (const percent of [1,25,50,75]) {
      await page.selectOption('select[aria-label="VR1 preset"]', String(percent));
      await page.waitForFunction(() => !dirty);
      await page.click("#verify");
      await page.waitForFunction(() => validation !== null);
      const result = await page.evaluate(() => ({...validation, source:compiled?.source}));
      assert.equal(result.fidelity, "Passed", result.detail);
      assert.equal(result.matched_reference, null);
      assert.ok(result.source.includes("return filter_sample(x, " + percent/100 + ");"));
    }
    assert.ok(await page.evaluate(() => !modePicker.querySelector('[value=vult]').disabled));
    await page.click("#load-contact");
    assert.equal(await page.inputValue('#ctl input[data-n="VR1"]'), "75");
    assert.equal(await page.evaluate(() => validation), null);
    await page.click("#load-contact");
    const potFile = page.waitForEvent("download");
    await page.click("#export");
    assert.match(fs.readFileSync(await (await potFile).path(),"utf8"), /return filter_sample\(x, 0\.75\)/);
    await page.click('[aria-label="Reset VR1"]');
    await page.waitForFunction(() => !dirty && matched?.id === "variable-rc");
    assert.equal(await page.inputValue('#ctl input[data-n="VR1"]'), "100");
    await page.click("#t2");
    await page.fill("#net","invalid netlist");
    assert.ok(await page.locator("#capture").isDisabled());
    assert.ok(await page.locator("#report").isDisabled());
    await page.click("#compare-tab");
    assert.ok(await page.locator("#prepare").isDisabled());
    await page.click("#history-tab");
    await page.getByLabel("Select run 2").check();
    await page.getByLabel("Select run 3").check();
    await page.click("#compare-runs");
    await page.waitForFunction(()=>comparisonEvidence?.mode==="runs");
    const savedWhileInvalid=page.waitForEvent("download");
    await page.click("#save-comparison");
    const savedComparison=JSON.parse(fs.readFileSync(await (await savedWhileInvalid).path()));
    assert.deepEqual(savedComparison.run_snapshots,expectedRuns);
    assert.ok(await page.locator("#capture").isDisabled());
    assert.ok(await page.locator("#report").isDisabled());
    await page.selectOption("#mode","io");
    assert.ok(await page.locator("#prepare").isDisabled());
    await page.click("#pre");
    // Complete native source graph is separate from playable scopes or hardware.
    await page.locator("#complete-source-only").check();
    const completeIds = await page.locator("#entries button").evaluateAll(items => items.map(item => item.dataset.id));
    assert.deepEqual([...completeIds].sort(), ["diode-bridge-arm","diode-clipper","len-popp-attenuator","rc-high-pass","rc-ladder","rc-low-pass","rlc-band-pass","rlc-high-pass","rlc-low-pass","sallen-key","variable-rc"]);
    assert.match(await page.locator('#entries button[data-id="len-popp-attenuator"] small').innerText(), /Complete source graph.*hardware unmeasured/);
    assert.match(await page.locator('#entries button[data-id="rc-low-pass"] small').innerText(), /Complete authored ideal schematic.*hardware unmeasured/);
    await page.locator("#complete-source-only").uncheck();
    assert.ok(await page.locator("#entries button").count() > completeIds.length);
    await page.fill("#search", "no-such-circuit");
    assert.equal(await page.innerText("#library-search-status"), "No circuit results.");
    await page.keyboard.press("Enter");
    assert.ok(await page.locator("#library").evaluate(el => el.open));
    await page.fill("#search", "RC");
    assert.ok(await page.locator("#entries button").count() > 1);
    await page.keyboard.press("Enter");
    assert.ok(await page.locator("#library").evaluate(el => el.open));
    await page.keyboard.press("Escape");
    assert.equal(await page.evaluate(() => document.activeElement.id), "pre");
    await page.keyboard.press("Enter");
    await page.fill("#search", "RC low-pass");
    assert.equal(await page.innerText("#library-search-status"), "One circuit result. Press Enter to open it.");
    await page.keyboard.press("Enter");
    assert.ok(!await page.locator("#library").evaluate(el => el.open));
    assert.equal(await page.evaluate(() => document.activeElement.id), "pre");
    assert.equal(await page.innerText("#current"), "RC low-pass");
    assert.equal(await page.locator("#source-completeness-status").getAttribute("data-state"),"verified");
    await page.evaluate(()=>{
      const slider=document.querySelector('input[data-n="R1"]');
      slider.value="0.5";slider.dispatchEvent(new Event('input'));
    });
    assert.equal(await page.locator("#source-completeness-status").getAttribute("data-state"),"modified");
    await page.evaluate(()=>openEntry(library.find(i=>i.id==="rc-low-pass")));
    assert.equal(await page.locator("#source-completeness-status").getAttribute("data-state"),"verified");
    await page.evaluate(()=>{
      const field=document.querySelector('#net');field.value+='\n';field.dispatchEvent(new Event('input'));
    });
    assert.equal(await page.locator("#source-completeness-status").getAttribute("data-state"),"unverified");
    await page.evaluate(()=>openEntry(library.find(i=>i.id==="rc-low-pass")));
    assert.equal(await page.locator("#source-completeness-status").getAttribute("data-state"),"verified");
    await page.evaluate(()=>openEntry(library.find(i=>i.id==="rc-ladder")));
    assert.equal(await page.locator("#source-completeness-status").getAttribute("data-state"),"verified");
    assert.match(await page.locator("#source-completeness-status").innerText(),/text definition.*nominal/);
    await page.locator("#load-contact").click();
    assert.equal(await page.locator("#source-completeness-status").getAttribute("data-state"),"unverified");
    await page.evaluate(()=>openEntry(library.find(i=>i.id==="rc-low-pass")));
    assert.equal(await page.locator("#source-completeness-status").getAttribute("data-state"),"verified");
    const convertRoute = "**/convert";
    let resumeConvert;
    const proceedConvert = new Promise(resolve => { resumeConvert = resolve; });
    const delayConvert = async route => {
      await proceedConvert;
      await route.continue();
    };
    await page.route(convertRoute, delayConvert);
    const exportDownload=page.waitForEvent("download");
    try {
      await Promise.all([page.waitForRequest(convertRoute), page.click("#export")]);
      await page.selectOption("#probe-node", {label:"IN"});
    } finally {
      resumeConvert();
      await page.unroute(convertRoute, delayConvert);
    }
    assert.match(fs.readFileSync(await (await exportDownload).path(),"utf8"),/fun filter_sample/);
    await page.selectOption("#probe-node", {label:"OUT"});
    assert.match(await page.innerText("#part-key"), /Resistor.*Ω/);
    assert.match(await page.innerText("#part-key"), /Capacitor.*F/);
    await page.focus("#wdf");
    await page.keyboard.press("Enter");
    for (const [id, name, signature] of [
      ["vult", "Circuit.vult", /wave digital filter[\s\S]*fun filter_sample/],
      ["cpp", "Circuit.hpp", /class Circuit final/],
    ]) {
      const download = page.waitForEvent("download");
      await page.click("#wdf-"+id);
      const file = await download;
      assert.equal(file.suggestedFilename(), name);
      assert.match(fs.readFileSync(await file.path(), "utf8"), signature);
    }
    await page.keyboard.press("Escape");
    assert.equal(await page.evaluate(()=>document.activeElement.id), "wdf");
    const rejectedWdf = await page.request.post(url + "/wdf", { data:"R1 in out 1k\nD1 out 0 DSI" });
    assert.equal(rejectedWdf.status(), 422);
    for (const bmcPdf of [process.env.BMC011_PDF, process.env.BMC011_SCAN_PDF].filter(Boolean)) {
      const original = fs.readFileSync(bmcPdf);
      await page.locator("#file").setInputFiles(bmcPdf);
      await page.locator("#reference-result").waitFor({ state: "visible" });
      assert.match(await page.locator("#bench #circuit-name").textContent(), /BMC011/);
      await page.click("#inspect-checks");
      const recordRequest = page.waitForEvent("download");
      await page.locator("#reference-download-card").click();
      const uploadedCard = JSON.parse(fs.readFileSync(await (await recordRequest).path(), "utf8"));
      assert.equal(uploadedCard.netlist_sha256,
        createHash("sha256").update(await page.locator("#reference-netlist").textContent()).digest("hex"));
      if (bmcPdf === process.env.BMC011_SCAN_PDF) {
        assert.match(await page.locator("#reference-status").textContent(), /Matched visible connections/);
      }
      await page.waitForFunction(() => document.querySelector("#reference-result audio").duration === 4);
      const downloads = [
        ["netlist", "bmc011-pins.cir", fs.readFileSync("fixtures/barton/bmc011-pins.cir")],
        ["vult", "bmc011_wave_animator.vult", fs.readFileSync("web/references/bmc011_wave_animator.vult")],
        ["audio", "bmc011-vult.wav", null],
      ];
      for (const [type, filename, content] of downloads) {
        const pending = page.waitForEvent("download");
        await page.locator("#reference-download-" + type).click();
        const download = await pending;
        assert.equal(download.suggestedFilename(), filename);
        const data = fs.readFileSync(await download.path());
        if (content) assert.deepEqual(data, content);
        else {
          assert.equal(data.toString("ascii", 0, 4), "RIFF");
          assert.equal(data.readUInt32LE(24), 48000);
          assert.equal(data.readUInt32LE(40), 4 * 48000 * 2);
          assert.notEqual(data.readInt16LE(44), data.readInt16LE(44 + 60 * 2));
        }
      }
      if (bmcPdf === process.env.BMC011_PDF) {
        const modified = Buffer.concat([original, Buffer.from("\n% changed revision\n")]);
        const fallback = await page.request.post(url + "/circuit-graph", {
          data: modified, headers: { "Content-Type": "application/pdf", "X-PDF-Intake": "1" },
        });
        assert.notEqual((await fallback.json()).kind, "verified_reference");
      }
      await page.locator("#file").setInputFiles("fixtures/raster/high_pass_scan.pdf");
      await page.locator("#pdf-intake").waitFor({ state: "visible" });
      assert.equal(await page.locator("#reference-result").isVisible(), false);
      console.log("BMC011 " + bmcPdf + ": verified three downloads, PCM audio, and fallback to scan review");
      await page.goto(url + "/");
    }
    await page.click("#pre");
    const studioUrl = page.url();
    const ids = await page.locator("#entries button").evaluateAll(items => items.map(item => item.dataset.id));
    assert.equal(ids.length, await page.evaluate(() => library.length));
    for (const id of ids) {
      await page.click('#entries button[data-id="' + id + '"]');
      await page.waitForFunction(id => {
        const entry = library.find(item => item.id === id);
        return document.querySelector("#current").textContent ===
          entry.name;
      }, id);
      assert.equal(page.url(), studioUrl);
      for (const selector of ["#circuit-workspace", "#validation-tab", "#play", "#export"])
        assert.ok(await page.locator(selector).isVisible(), id + " " + selector);
      assert.equal(await page.locator("#bench #circuit-name").textContent(), await page.locator("#current").textContent());
      assert.equal(await page.locator("#overview-tab").getAttribute("aria-selected"), "true");
      const original = await page.evaluate(id => library.find(entry => entry.id === id).source_asset, id);
      const sourceLink = page.getByRole("link", { name: "Open source file" });
      assert.ok(await sourceLink.isVisible(), id);
      const sourceUrl = new URL(await sourceLink.getAttribute("href"), studioUrl).href;
      if (original.startsWith("https://")) {
        assert.equal(sourceUrl, original);
      } else {
        assert.equal(sourceUrl, url + "/studio/sources/" + id + "/" + original.split("/").at(-1));
        const file = await page.request.get(sourceUrl);
        assert.equal(file.status(), 200);
        assert.deepEqual(await file.body(), fs.readFileSync(original));
      }
      assert.ok(await page.locator("#original-view").isVisible());
      if (["bmc011","relaxation-oscillator","differential-drive","cgs26","monotron-delay"].includes(id)) {
        const settings = page.locator("#live-controls input");
        const nominal = await page.locator("#reference-source").textContent();
        await page.click("#play");
        await page.waitForSelector('#play[aria-pressed="true"]');
        await settings.first().press("Home");
        await page.selectOption("#osc-output",{index:1});
        assert.notEqual(await page.locator("#reference-source").textContent(), nominal);
        assert.ok(await page.evaluate(()=>liveSession.trace.every(Number.isFinite) && maxAbs(liveSession.trace)>0));
        if (id === "differential-drive") {
          await page.getByLabel("Each emitter", {exact:true}).press("End");
          await page.getByLabel("Current gain β", {exact:true}).selectOption({label:"100"});
          const edited = await page.locator("#reference-source").textContent();
          assert.ok(edited.includes("470.0, 100.0, samplerate()"));
          assert.ok(edited.includes("1000.0, 2.0, 10.0e-9, 1.0"));
          await settings.first().press("End");
          await page.getByLabel("Tail current", {exact:true}).press("End");
          assert.match(await page.innerText("#live-status"), /collector saturation/);
          await page.selectOption("#osc-output", {index:3});
          assert.ok((await page.locator("#reference-source").textContent()).includes("10.0e-9, 3.0"));
        }
        if (id === "bmc011") {
          assert.match(await page.locator("#reference-source").textContent(), /potA = resistance - 0\.0/);
          const result = await page.evaluate(async () => {
            const fullScale = await monoWav([1]).arrayBuffer();
            if (new DataView(fullScale).getInt16(44,true) !== 32767) throw Error("PCM overflow");
            const next = makeVoice(liveSession);
            const wav = monoWav(Float32Array.from({length:96000}, () => next()/11));
            const transfer = new DataTransfer();
            transfer.items.add(new File([wav], "loopback.wav", {type:"audio/wav"}));
            document.querySelector("#live-scale").value = "11";
            document.querySelector("#live-recording").files = transfer.files;
            await compareLiveCapture();
            return document.querySelector("#live-comparison").textContent;
          });
          assert.match(result, /^RMS error /);
          assert.ok(parseFloat(result.slice(10)) < .0002, result);
        }
        await page.click("#live-reset");
        assert.ok(await page.locator("#live-report").isHidden());
        assert.equal(await page.locator("#reference-source").textContent(), nominal);
        await page.click("#play");
      }
      const emulatorLink = page.getByRole("link", { name: "Open Monotron emulator" });
      if (id === "monotron-delay") {
        assert.equal(await emulatorLink.count(), 1);
        const popupPromise = page.waitForEvent("popup");
        await emulatorLink.click();
        const emulator = await popupPromise;
        await emulator.waitForLoadState();
        assert.equal(emulator.url(), url + "/references/poc-00");
        assert.match(await emulator.title(), /Monotron Delay behavioral player/);
        const samples = await emulator.evaluate(() => {
          const state = engine.Player_instrument_init();
          return Array.from({length:1024}, () =>
            engine.Player_instrument(state,0,220,1,2,.15,0,1800,.18,.45,.7,0));
        });
        assert.ok(samples.every(Number.isFinite) && samples.some(x=>Math.abs(x)>.01));
        await emulator.close();
      } else {
        assert.equal(await emulatorLink.count(), 0);
      }
      await page.click("#validation-tab");
      assert.ok(await page.locator("#validation").isVisible());
      await page.click("#pre");
    }
    await page.click('[data-id="relaxation-oscillator"]');
    await page.waitForFunction(() => document.querySelector("#trace-summary").textContent.includes("frequency difference"));
    await page.click("#inspect-checks");
    assert.match(await page.locator("#square-error").textContent(), /RMS error/);
    assert.match(await page.locator("#buffered-error").textContent(), /RMS error/);
    await page.selectOption("#osc-output", {index:1});
    await page.waitForFunction(() => document.querySelector("#reference-result audio").duration === 4);
    await page.click("#play");
    await page.waitForSelector('#play[aria-pressed="true"]');
    await page.click("#t3");
    assert.match(await page.textContent("#reference-source"), /fun process/);
    await page.click("#pre");
    await page.click('[data-id="rc-low-pass"]');
    assert.ok(await page.locator("#bench").isVisible());
    assert.ok(await page.locator("#live-circuit").isVisible());
    assert.equal(await page.getAttribute("#play","aria-pressed"), "false");
    assert.ok(await page.locator("#reference-source").isHidden());
    const vultSource = await page.request.get(url + "/references/falstad_oscillator.vult");
    assert.equal(vultSource.status(), 200);
    assert.match(await vultSource.text(), /fun process/);
    await page.goto(url + "/");
    await page.evaluate(text => {
      const dataTransfer = new DataTransfer();
      dataTransfer.items.add(new File([text], "bridge.cir", {type:"text/plain"}));
      document.dispatchEvent(new DragEvent("drop", {dataTransfer, cancelable:true}));
    }, fs.readFileSync("examples/bridge_rc.cir", "utf8"));
    await page.locator("#msg").getByText(/Vult export available/).waitFor();
    assert.match(await page.locator("#vult").textContent(), /Passive network/);
    await page.click("#audition-import");
    await page.waitForSelector('#play[aria-pressed="true"]');
    await page.click("#check-import");
    await page.locator("#verify-status").getByText(/peak impulse error/).waitFor();
    assert.equal(await page.evaluate(() => validation.fidelity), "Passed");
    await page.setInputFiles("#file", {name:"divider.cir", mimeType:"text/plain",
      buffer:Buffer.from("R1 in out 10k\nR2 out 0 10k")});
    await page.locator("#import-file").getByText(/divider.cir/).waitFor();
    await page.locator("#msg").getByText(/Vult export available/).waitFor();
    assert.equal(await page.getAttribute("#play","aria-pressed"), "false");
    await page.click("#check-import");
    await page.locator("#verify-status").getByText(/peak impulse error/).waitFor();
    assert.equal(await page.evaluate(() => validation.fidelity), "Passed");
    await page.setInputFiles("#file", {name:"clipper.cir", mimeType:"text/plain",
      buffer:Buffer.from("R1 in out 1k\nD1 out 0 1N4148")});
    await page.locator("#save-graph").waitFor();
    assert.match(await page.locator("#msg").textContent(), /D1.*1n4148/);
    assert.equal(await page.locator("#audition-import").isVisible(), false);
    const graphDownload = page.waitForEvent("download");
    await page.click("#save-graph");
    const recognized = JSON.parse(fs.readFileSync(await (await graphDownload).path(), "utf8"));
    assert.deepEqual(recognized.components[1].pins.map(pin=>pin.role), ["anode","cathode"]);
    for (const id of ["diode-clipper", "diode-bridge-arm"]) {
      await page.click("#pre");
      await page.click('[data-id="'+id+'"]');
      await page.waitForFunction(()=>analysis?.dc_transfer?.length===201);
      const labels=await page.locator('#svg .comp text').evaluateAll(items=>items.map(el=>{
        const {x,y,width,height}=el.getBBox();
        return {x,y,width,height};
      }));
      for(const [i,a] of labels.entries())for(const b of labels.slice(i+1)){
        assert.ok(a.x+a.width<=b.x || b.x+b.width<=a.x || a.y+a.height<=b.y || b.y+b.height<=a.y,
          id+' component labels overlap');
      }
      await page.click("#validation-tab");
      await page.click("#verify");
      await page.waitForFunction(()=>validation!==null);
      const checked=await page.evaluate(()=>validation);
      assert.equal(checked.fidelity, "Passed", checked.detail);
      assert.equal(checked.dc_points.length, 9);
      await page.waitForFunction(()=>measurement!==null);
      assert.match(await page.locator('#readings').textContent(), /27 °C/);
      assert.match(await page.locator('#dc-offset').textContent(), / V$/);
      assert.equal(await page.evaluate(()=>snapshot().independent_comparison),'ngspice_dc');
      assert.equal(await page.locator('#mode option[value=spice]').evaluate(option=>option.disabled),true);
      await page.click("#play");
      await page.waitForSelector('#play[aria-pressed="true"]');
      await page.click("#play");
      await page.evaluate(()=>{
        const slider=document.querySelector('[data-n="R1"]');
        slider.value="0.25";
        slider.dispatchEvent(new Event("input"));
      });
      await page.waitForFunction(()=>!dirty && !matched && !validation);
      await page.click("#verify");
      await page.waitForFunction(()=>validation!==null);
      assert.deepEqual(await page.evaluate(()=>[validation.fidelity,validation.dc_points.length]),["Passed",0]);
      console.log(id,checked.detail);
    }
    await page.setInputFiles("#file","examples/diode_clipper.cir");
    await page.locator("#vult").getByText(/Static Shockley/).waitFor();
    assert.match(await page.inputValue("#net"),/d2 0 out dsi/i);
    await page.evaluate(()=>load("R1 in out 1k\nC1 out 0 10n\nD1 out 0 DGE"));
    await page.click("#validation-tab");
    await page.click("#verify");
    await page.waitForFunction(()=>validation!==null);
    assert.deepEqual(await page.evaluate(()=>[validation.fidelity,validation.dc_points?.length]),["Passed",0]);
    assert.match(await page.innerText("#scope-note"),/Transient ramp/);
    const rampGate = page.locator("#gates summary").filter({hasText:"Ramp agreement"});
    assert.match(await rampGate.innerText(), /Ramp agreement\s*Passed/);
    await rampGate.focus();
    await page.keyboard.press("Enter");
    assert.equal(await rampGate.locator("..").evaluate(el => el.open), true);
    assert.match(await rampGate.locator("..").innerText(), /201-sample ramp from rest at 48 kHz.*browser vs compiled Vult only.*SPICE, zero-order hold \(ZOH\) and hardware not tested/);
    assert.equal(await page.locator("#gates summary").filter({hasText:"Fidelity"}).count(), 0);
    const textCircuit = "R1 in out 10k\nC1 out 0 100n\n";
    for (const [name, data] of [
      ["example.txt", textCircuit],
      ["example.netlist", textCircuit],
      ["example.md", "# Example\r\n\r\n```spice\r\n" + textCircuit.replaceAll("\n", "\r\n") + "```\r\n"],
    ]) {
      const upload = page.waitForResponse(result => result.url() === url + "/circuit-graph");
      await page.locator("#file").setInputFiles({ name, mimeType: "application/octet-stream", buffer: Buffer.from(data) });
      const response = await upload;
      assert.equal(response.status(), 200);
      const { graph } = await response.json();
      assert.equal(graph.components[0].origin.line, name.endsWith(".md") ? 4 : 1);
      await page.locator("#vult").getByText(/fun filter_sample/).waitFor();
      await page.getByRole("button", { name: "Download Vult", exact: true }).waitFor();
    }

    for (const [extension, encoded] of Object.entries(image_uploads)) {
      const buffer = Buffer.from(encoded, "base64");
      const upload = page.waitForResponse(result => result.url() === url + "/circuit-graph");
      await page.locator("#file").setInputFiles({ name: "scan." + extension, mimeType: "application/octet-stream", buffer });
      const response = await upload;
      assert.equal(response.status(), 422);
      const payload = await response.json();
      const sha = createHash("sha256").update(buffer).digest("hex");
      assert.equal(payload.review.pdf_sha256, sha);
      assert.deepEqual(payload.review.image_size, [1684, 1191]);
      await page.locator("#msg").getByText(/Open Manual review/).waitFor();
      assert.equal(await page.locator("#pdf-intake").evaluate(details => details.open), false);
      await page.locator("#pdf-intake summary").click();
      await page.locator("#pdf-review img").waitFor();

      if (extension === "png" && raster_reports) {
        const headers = { "Content-Type": "image/png",
          "X-Raster-Review": encodeURIComponent(JSON.stringify({ ...image_selection, pdf_sha256: sha })) };
        const proposed = await page.request.post(url + "/raster-proposal", { data: buffer, headers });
        assert.equal(proposed.status(), 200);
        const { draft_review } = await proposed.json();
        assert.ok(draft_review);
        headers["X-Raster-Review"] = encodeURIComponent(JSON.stringify({ ...draft_review, confirmed: true }));
        const exported = await page.request.post(url + "/raster-export", { data: buffer, headers });
        assert.equal(exported.status(), 200);
        assert.equal(await exported.text(), raster_vult.high_pass_scan);
      }
    }

    let maxError = 0;
    const cases = [
      [fixture, 10000, 100e-9, "10k", "100n"],
      [replacePdfToken(fixture, "<31306b>", "<32306b>"), 20000, 100e-9, "20k", "100n"],
      [replacePdfToken(fixture, "<3130306e>", "<3230306e>"), 10000, 200e-9, "10k", "200n"],
    ];
    for (const [pdf, r, c, rText, cText] of cases) {
      const uploaded = page.waitForResponse(res => res.url() === url + "/circuit-graph");
      const chooser = page.waitForEvent("filechooser");
      await page.getByRole("button", { name: "Convert circuit" }).click();
      await (await chooser).setFiles({ name: "rc.pdf", mimeType: "application/pdf", buffer: pdf });
      const result = await uploaded;
      assert.equal(result.status(), 200);
      const { netlist: fromPdf, graph: drawingGraph } = await result.json();
      await page.waitForFunction(text => document.querySelector("#net").value === text, fromPdf);
      await page.locator("#vult").getByText(/fun filter_sample/).waitFor();
      assert.equal(await page.locator("#pdf-intake").evaluate(details => details.open), false);
      const download = page.waitForEvent("download");
      await page.getByRole("button", { name: "Download Vult", exact: true }).click();
      assert.match(fs.readFileSync(await (await download).path(), "utf8"), /fun filter_sample/);
      const compiled = await page.request.post(url + "/analyze", { data: pdf });
      assert.equal(compiled.status(), 200);
      const { kernel, graph: compilerGraph } = await compiled.json();
      assert.deepEqual(drawingGraph, compilerGraph);
      const pdfModel = await studioResponse(page, fromPdf, kernel);
      const textModel = await studioResponse(page, `R1 in out ${rText}\nC1 out 0 ${cText}`);
      assert.deepEqual(pdfModel.graph, textModel.graph);
      const textUpload = page.waitForResponse(res => res.url() === url + "/circuit-graph");
      await page.locator("#file").setInputFiles({
        name: "rc.cir", mimeType: "text/plain",
        buffer: Buffer.from(`R1 in out ${rText}\nC1 out 0 ${cText}`),
      });
      const textGraphResponse = await textUpload;
      assert.equal(textGraphResponse.status(), 200);
      await page.waitForFunction(() => document.querySelector("#graph-sources").textContent.includes("Netlist line 2"));
      const { graph: textGraph } = await textGraphResponse.json();
      const topology = graph => graph.components.map(({ id, kind, pins, value }) =>
        [id, kind, pins.map(pin => pin.node), value]);
      assert.deepEqual(topology(drawingGraph), topology(textGraph));
      assert.ok(drawingGraph.components.every(part => part.origin.page === 1
        && part.pins.every(pin => pin.point.length === 2)));
      assert.deepEqual(textGraph.components.map(part => part.origin.line), [1, 2]);
      assert.deepEqual(pdfModel.impulse, textModel.impulse);
      const error = Math.max(...pdfModel.impulse.map((sample, index) => Math.abs(sample - pdfModel.vult[index])));
      assert.ok(error < 1e-8, String(error));
      maxError = Math.max(maxError, error);
      const cutoff = rate / Math.PI * Math.atan(1 / (2 * rate * r * c));
      const [gain] = response(pdfModel.impulse, cutoff);
      assert.ok(Math.abs(gain + 3.0103) < 0.001, String(gain));
      console.log(`RC ${rText}/${cText}: ${cutoff.toFixed(4)} Hz at ${gain.toFixed(4)} dB`);
    }
    console.log(`Maximum Studio–Vult impulse error: ${maxError.toExponential(3)}`);

    await page.locator("#file").setInputFiles({
      name: "rotated.pdf", mimeType: "application/pdf", buffer: Buffer.from(rotated_pdf, "base64"),
    });
    await page.locator("#source-preview").waitFor();
    await page.getByRole("button", { name: "C1", exact: true }).click();
    await page.waitForFunction(() => {
      const image = document.querySelector("#source-image");
      return image.complete && image.naturalWidth > 0;
    });
    const overlay = await page.evaluate(() => {
      const svg = document.querySelector("#source-markers");
      const [x0, y0, width, height] = svg.getAttribute("viewBox").split(" ").map(Number);
      const image = document.querySelector("#source-image");
      const canvas = document.createElement("canvas");
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      const context = canvas.getContext("2d");
      context.drawImage(image, 0, 0);
      return [...svg.querySelectorAll("circle")].map(circle => {
        const x = Math.round((Number(circle.getAttribute("cx")) - x0) * canvas.width / width);
        const y = Math.round((Number(circle.getAttribute("cy")) - y0) * canvas.height / height);
        const pixels = context.getImageData(x - 2, y - 2, 5, 5).data;
        return pixels.some((value, i) => i % 4 === 0 && value < 120);
      });
    });
    assert.deepEqual(overlay, [true, true]);
    console.log("Rotated PDF overlay matches both capacitor terminals on the rendered page");

    const rejectedPath = page.waitForResponse(res => res.url() === url + "/circuit-graph");
    await page.locator("#file").setInputFiles({
      name: "open-path.pdf", mimeType: "application/pdf", buffer: Buffer.from(open_path_pdf, "base64"),
    });
    assert.equal((await rejectedPath).status(), 422);
    await page.waitForFunction(() => document.querySelector("#msg").textContent.includes("unresolved wire"));
    assert.match(await page.locator("#source-selection").textContent(), /C1 terminals/);

    await page.locator("#file").setInputFiles("fixtures/kicad/series_rlc.pdf");
    await page.locator("#graph-sources").getByRole("button", { name: "L1", exact: true }).click();
    await page.locator("#source-selection").getByText(/L1 terminals/).waitFor();
    assert.equal(await page.locator("#source-markers circle").count(), 2);
    await page.locator("#file").setInputFiles("fixtures/kicad/series_rlc_joined.pdf");
    await page.locator("#msg").getByText(/L1 has both ends on one node/).waitFor();

    await page.locator("#file").setInputFiles("fixtures/kicad/sallen_key.pdf");
    await page.locator("#graph-sources").getByRole("button", { name: "O1", exact: true }).click();
    await page.locator("#source-selection").getByText(/O1 terminals/).waitFor();
    assert.deepEqual(await page.locator("#source-markers circle title").allTextContents(),
      ["Output", "Inverting input", "Non-inverting input"]);
    await page.locator("#file").setInputFiles("fixtures/kicad/sallen_key_swapped.pdf");
    await page.locator("#msg").getByText(/OUT feedback to the inverting input/).waitFor();

    const ladder = fs.readFileSync("examples/loaded_rc.cir", "utf8");
    const multipagePdf = "examples/loaded_rc_multipage.pdf";
    await page.locator("#file").setInputFiles(multipagePdf);
    await page.locator("#graph-sources").getByText("PDF page 1 · line 3").waitFor({ state: "attached" });
    await page.locator("#graph-sources").getByText("PDF page 2 · line 3").waitFor({ state: "attached" });
    assert.deepEqual(await page.locator("#pdf-pages li").allTextContents(),
      ["Page 1 · Text only · selectable text", "Page 2 · Text only · selectable text"]);

    const activeInspectionCircuit = () => page.evaluate(() => [
      document.querySelector("#current").textContent, document.querySelector("#net").value,
    ]);
    const beforeInspection = await activeInspectionCircuit();
    const inspectionConversions = [];
    const onInspectionRequest = request => {
      if (request.method() === "POST" && new URL(request.url()).pathname.endsWith("/convert"))
        inspectionConversions.push(request.url());
    };
    page.on("request", onInspectionRequest);
    try {
      for (const [file, guidance] of [
        ["fixtures/raster/and_gate.png", /For a board photo.*hidden traces/],
        ["fixtures/raster/high_pass_scan.pdf", /use Open Manual review/],
      ]) {
        await page.locator("#file").setInputFiles(file);
        await page.locator("#inspect-upload").click();
        await page.locator("#inspection-next").getByText(guidance).waitFor();
        assert.match(await page.locator("#inspection-next").textContent(), /verified KiCad XML or supported SPICE/);
        const summary = await page.locator("#inspection-summary").textContent();
        assert.match(summary, /Image-based candidates.*geometry groups.*detected gap candidates/);
        assert.doesNotMatch(summary, /wire groups/);
        if (/ · 0 detected gap candidates/.test(summary))
          assert.match(summary, /No detected gaps does not verify continuity/);
        assert.equal(await page.locator("#inspection-groups-label").textContent(), "Geometry groups");
        const marks = page.getByRole("checkbox", {name:"Overlay markers", exact:true});
        assert.ok(await marks.isChecked());
        await marks.press("Space");
        assert.ok(!(await marks.isChecked()));
        await marks.press("Space");
        await page.getByRole("img", {name:"Image with detected shape candidates", exact:true}).waitFor();
        assert.match(await page.locator("#inspection-legend").textContent(), /not electrical connections/);
        assert.deepEqual(await activeInspectionCircuit(), beforeInspection);
        await page.locator("#close-inspection").press("Enter");
        assert.equal(await page.evaluate(() => document.activeElement.id), "inspect-upload");
      }
      assert.deepEqual(inspectionConversions, []);
    } finally {
      page.off("request", onInspectionRequest);
    }

    await page.locator("#file").setInputFiles({
      name: "mixed.pdf", mimeType: "application/pdf", buffer: Buffer.from(mixed_pdf, "base64"),
    });
    await page.locator("#msg").getByText(/Image-based schematic content needs review/).waitFor();
    assert.deepEqual(await page.locator("#pdf-pages li").allTextContents(),
      ["Page 1 · Mixed vector and image · selectable text", "Page 2 · Raster image"]);
    await page.waitForFunction(() => document.querySelector("#pdf-review img").naturalWidth > 0);
    assert.match(await page.locator("#pdf-review figcaption").textContent(), /^Page 1/);
    await page.click("#inspect-upload");
    await page.locator("#inspection-body").waitFor();
    const secondPage = "**/schematic-review?page=2";
    let continueInspection;
    const proceedInspection = new Promise(resolve => { continueInspection = resolve; });
    const delayInspection = async route => {
      await proceedInspection;
      await route.continue().catch(() => {});
    };
    await page.route(secondPage, delayInspection);
    try {
      await Promise.all([page.waitForRequest(secondPage), page.selectOption("#inspection-page","2")]);
      assert.ok(await page.locator("#inspection-body").isHidden());
      await page.locator("#close-inspection").press("Enter");
      assert.equal(await page.evaluate(()=>document.activeElement.id), "inspect-upload");
    } finally {
      continueInspection();
      await page.unroute(secondPage, delayInspection);
    }
    await page.locator("#inspect-upload").press("Enter");
    await page.locator("#inspection-body").waitFor();
    assert.equal(await page.inputValue("#inspection-page"),"2");
    const reviewFile = page.waitForEvent("download");
    await page.click("#save-inspection");
    const reviewData = JSON.parse(fs.readFileSync(await (await reviewFile).path(),"utf8"));
    assert.equal(reviewData.page,2);
    assert.equal(reviewData.status,"needs_review");
    assert.equal(reviewData.sha256,createHash("sha256").update(Buffer.from(mixed_pdf,"base64")).digest("hex"));
    assert.ok(!("preview" in reviewData || "source" in reviewData));

    await page.locator("#file").setInputFiles("fixtures/raster/high_pass_open_scan.pdf");
    await page.locator("#pdf-pages").getByText("Page 1 · Raster image", { exact: true }).waitFor({ state: "attached" });
    assert.ok(await page.getByRole("button", { name: "Check a straight span" }).isHidden());
    await page.getByRole("heading", {name: "Needs your review"}).waitFor();
    const openReview = page.getByRole("button", { name: "Open Manual review" });
    await openReview.press("Enter");
    assert.equal(await page.evaluate(() => document.activeElement.id), "pdf-details-label");
    await page.setViewportSize({ width: 320, height: 800 });
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.waitForFunction(() => document.querySelector("#pdf-review img").naturalWidth > 0);
    const reviewImage = page.locator("#pdf-review img");
    const reviewBox = await reviewImage.boundingBox();
    for (const [start, end, expected] of [
      [285, 291, "Continuous dark pixels along this span."],
      [275, 284, /Longest gap · [1-9][0-9]* preview pixels/],
    ]) {
      await page.getByRole("button", { name: "Check a straight span" }).click();
      for (const y of [start, end]) {
        await reviewImage.click({ position: { x: 410.4 / 842 * reviewBox.width, y: y / 595.5 * reviewBox.height } });
      }
      await page.locator("#ink-result").getByText(expected).waitFor();
      assert.equal(await page.locator("#review-overlay line").count(), 1);
    }

    if (raster_reports) {
      const importReport = variant => page.locator("#proposal-file").setInputFiles({
        name: "report.json", mimeType: "application/json",
        buffer: Buffer.from(JSON.stringify(raster_reports[variant])),
      });
      const draft = raster_reports.high_pass_scan.draft_review;
      for (const [variant, review, message] of [
        ["high_pass_scan", draft, /Confirm/],
        ["high_pass_open_scan", {...draft, confirmed: true,
          pdf_sha256: raster_reports.high_pass_open_scan.pdf_sha256}, /R1\.2/],
      ]) {
        const rejected = await page.request.post(url + "/raster-export", {
          data: fs.readFileSync(`fixtures/raster/${variant}.pdf`),
          headers: {"Content-Type": "application/pdf",
            "X-Raster-Review": encodeURIComponent(JSON.stringify(review))},
        });
        assert.equal(rejected.status(), 422);
        assert.match(await rejected.text(), message);
      }
      await importReport("high_pass_scan");
      await page.locator("#proposal-message").getByText(/different PDF/).waitFor();
      await importReport("high_pass_open_scan");
      await page.locator("#proposal-evidence").getByText(/R1\.2.*6 gap samples/).waitFor();
      assert.ok(await page.locator("#proposal-export").isHidden());
      async function requestProposal(button) {
        const generated = page.waitForResponse(response => response.url().endsWith("/raster-proposal"), { timeout: 65000 });
        await button.click();
        assert.equal((await generated).status(), 200);
      }
      const generateOnPage = async () => {
        const image = page.locator("#pdf-review img");
        await page.waitForFunction(() => document.querySelector("#pdf-review img").naturalWidth > 0);
        await page.getByRole("button", { name: "Mark region and anchors" }).click();
        const box = await image.boundingBox();
        for (const [x, y] of [[640, 430], [920, 620], [691, 490], [878, 490], [821, 590]]) {
          await image.click({ position: {x: x / 1684 * box.width, y: y / 1191 * box.height} });
        }
        await page.locator("#proposal-message").getByText(/Check the coordinates/).waitFor();
        for (const [id, value] of [["start", "640, 430"], ["end", "920, 620"],
          ["in", "691, 490"], ["out", "878, 490"], ["ground", "821, 590"]]) {
          await page.locator("#proposal-" + id).fill(value);
        }
        await requestProposal(page.getByRole("button", { name: "Generate proposals" }));
      };
      await generateOnPage();
      await page.locator("#proposal-evidence").getByText(/R1\.2.*6 gap samples/).waitFor();
      assert.ok(await page.locator("#proposal-export").isHidden());


      for (const variant of ["high_pass_scan", "low_pass_scan"]) {
        await page.locator("#file").setInputFiles(`fixtures/raster/${variant}.pdf`);
        await page.locator("#pdf-pages").getByText("Page 1 · Raster image", { exact: true }).waitFor({ state: "attached" });
        await page.locator("#pdf-details-label").click();
        if (variant === "high_pass_scan") {
          await requestProposal(page.locator("#proposal-auto"));
          await page.waitForFunction(()=>document.querySelector("#proposal-in").value==="691, 490");
          assert.equal(await page.inputValue("#proposal-out"), "878, 490");
          assert.equal(await page.inputValue("#proposal-ground"), "821, 590");
        } else await generateOnPage();
        await page.locator("#proposal-message").getByText(/Review the highlighted routes/).waitFor();
        assert.equal(await page.locator("#proposal-overlay polyline").count(), 4);
        await page.locator("#proposal-evidence summary").first().click();
        await page.getByRole("button", { name: /Inspect crop/ }).first().click();
        await page.locator("#proposal-crop").waitFor();
        assert.ok(await page.locator("#proposal-crop").evaluate(canvas => canvas.width > 0 && canvas.height > 0));
        assert.ok(await page.locator("#proposal-export").isDisabled());
        await page.locator("#proposal-confirm").check();
        const capacitor = page.getByLabel("C Value", { exact: true });
        await capacitor.fill("");
        assert.ok(await page.locator("#proposal-export").isDisabled());
        await page.setViewportSize({ width: 320, height: 800 });
        await page.locator("#proposal-message").getByText(/valid C Value/).waitFor();
        await page.getByRole("button", { name: "Go to next label" }).press("Enter");
        assert.ok(await capacitor.evaluate(input => input === document.activeElement));
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        await capacitor.fill("100n");
        assert.ok(await page.getByRole("button", { name: "Go to next label" }).isHidden());
        await page.setViewportSize({ width: 1280, height: 720 });
        await page.locator("#proposal-confirm").check();
        const downloaded = page.waitForEvent("download");
        await page.locator("#proposal-export").click();
        assert.equal(fs.readFileSync(await (await downloaded).path(), "utf8"), raster_vult[variant]);
        assert.equal(await page.locator("#vult").textContent(), raster_vult[variant]);
        assert.equal(await page.locator("#ctl input").count(), 2);
        await page.locator("#ctl input").first().fill("0.5");
        await page.locator("#t3").click();
        await page.locator("#vult").getByText(/fun filter_sample/).waitFor();
        assert.notEqual(await page.locator("#vult").textContent(), raster_vult[variant]);
      }
    }

    const dc = [];
    for (const load of ["22k", "44k"]) {
      const netlist = ladder.replace("22k", load);
      const compiled = await page.request.post(url + "/analyze", {
        data: netlist, headers: { "Content-Type": "text/plain" },
      });
      assert.equal(compiled.status(), 200);
      const model = await compiled.json();
      assert.equal(model.kind, "rc_ladder");
      const { impulse, vult } = await studioResponse(page, netlist, model.kernel);
      const error = Math.max(...impulse.map((sample, i) => Math.abs(sample - vult[i])));
      assert.ok(error < 1e-8, String(error));
      for (const [frequency, gain, phase] of spice[load]) {
        const measured = response(vult, frequency);
        assert.ok(Math.abs(measured[0] - gain) < 0.01, `${frequency} Hz gain`);
        assert.ok(Math.abs(measured[1] - phase) < 0.1, `${frequency} Hz phase`);
      }
      dc.push(vult.reduce((sum, sample) => sum + sample, 0));
      console.log(`RC ladder (${load} load): Studio–Vult impulse error ${error.toExponential(3)}`);
    }
    assert.ok(Math.abs(dc[0] - 22 / 47) < 1e-8);
    assert.ok(Math.abs(dc[1] - 44 / 69) < 1e-8);

    for (const [fixtureName, kind, reference, before, after, dcGain] of [
      ["series_rlc", "rlc_low_pass", "rlc", "100m", "200m", 1],
      ["series_rlc_band_pass", "rlc_band_pass", "rlc_band_pass", "100m", "200m", 0],
      ["series_rlc_high_pass", "rlc_high_pass", "rlc_high_pass", "100m", "200m", 0],
      ["sallen_key", "sallen_key", "sallen_key", "20n", "40n", 1],
    ]) {
      const baseline = fs.readFileSync(`examples/${fixtureName}.cir`, "utf8");
      const variants = [[baseline, reference], [baseline.replace(before, after), reference + "_changed"]];
      const measurements = [];
      let maxImpulseError = 0, maxGainError = 0, maxPhaseError = 0;
      for (const [netlist, key] of variants) {
        const compiled = await page.request.post(url + "/analyze", {
          data: netlist, headers: { "Content-Type": "text/plain" },
        });
        assert.equal(compiled.status(), 200);
        const model = await compiled.json();
        assert.equal(model.kind, kind);
        const { impulse, vult } = await studioResponse(page, netlist, model.kernel);
        maxImpulseError = Math.max(maxImpulseError, ...impulse.map((sample, i) => Math.abs(sample - vult[i])));
        assert.ok(Math.abs(vult.reduce((sum, sample) => sum + sample, 0) - dcGain) < 1e-8);
        measurements.push(spice[key].map(([frequency, gain, phase]) => {
          const actual = response(vult, frequency);
          maxGainError = Math.max(maxGainError, Math.abs(actual[0] - gain));
          maxPhaseError = Math.max(maxPhaseError, Math.abs(actual[1] - phase));
          return actual;
        }));
      }
      assert.ok(maxImpulseError < 1e-8, String(maxImpulseError));
      assert.ok(maxGainError < 0.01 && maxPhaseError < 0.1, `${maxGainError} dB, ${maxPhaseError}°`);
      assert.ok(measurements[0].some(([gain], i) => Math.abs(gain - measurements[1][i][0]) > 1));
      console.log(`${kind}: impulse error ${maxImpulseError.toExponential(3)}, ngspice errors ${maxGainError.toExponential(3)} dB / ${maxPhaseError.toExponential(3)}°`);
    }

    const behavior = await page.evaluate(() => {
      const dsp = liveKernels, settings=[220,0,2,.25,1,1800,.05,.7,.7];
      const state = dsp.Monotron_delay_instrument_init();
      const tap = Array.from({length:6000},(_,i)=>dsp.Monotron_delay_instrument(state,Number(i===0),...settings,6));
      const muted = dsp.Monotron_delay_instrument_init();
      return {
        delay:tap.findIndex(x=>Math.abs(x)>1e-8),
        silent:Math.abs(dsp.Monotron_delay_instrument(muted,0,...settings,0)),
        logic:[0,1,2,3].map(i=>dsp.Cgs26_logic(-3,2,1,i))
      };
    });
    assert.deepEqual(behavior,{delay:2400,silent:0,logic:[2,-2,-3,3]});
    await page.locator("#file").setInputFiles("examples/monotron_DELAY_sch.pdf");
    await page.getByText('Monotron Delay loaded.',{exact:false}).waitFor();
    assert.match(await page.locator("#reference-source").textContent(), /fun instrument/);
    await page.click("#inspect-upload");
    await page.fill("#inspection-filter","R71");
    await page.locator("#inspection-items button").first().click();
    assert.match(await page.textContent("#inspection-detail"),/R71.*4.7K.*Pin groups/);
    const labels=await page.locator("#inspection-map text").allTextContents();
    assert.equal(new Set(labels).size,2);
    assert.ok(labels.every(label=>/^W[0-9]+$/.test(label)));
    await page.uncheck("#inspection-wires");
    assert.equal(await page.locator("#inspection-map text").count(),0);
    await page.check("#inspection-wires");
    for (const [name, roles] of [["F3",["drain","gate","source"]],["IC5",Array.from({length:16},(_,i)=>String(i+1))]]) {
      await page.fill("#inspection-filter",name);
      await page.locator("#inspection-items button").filter({hasText:new RegExp("^"+name+" ")}).first().click();
      const pins=await page.locator("#inspection-map text").allTextContents();
      assert.deepEqual(pins.map(pin=>pin.split(" · ")[0]),roles);
      assert.ok(pins.every(pin=>/ · W[0-9]+$/.test(pin)));
      if (name==="F3") assert.equal(new Set(pins.map(pin=>pin.split(" · ")[1])).size,3);
    }
    await page.click("#close-inspection");
    await page.click('#audit');
    await page.locator("#audit-panel").waitFor();
    assert.equal(await page.locator("#audit-terminals li").count(), 6);
    await page.locator("#audit-simulate").click();
    const netlist = await page.locator("#net").inputValue();
    assert.match(netlist, /R71 in series 4.7k\nC21 series out 3300p\nR73 in out 5.6k/);
    let maxGain = 0, maxPhase = 0;
    const measured = {};
    for (const capacitance of ["3300p", "6600p"]) {
      const reference = spice[capacitance];
      const variant = netlist.replace("3300p", capacitance);
      const compiled = await page.request.post(url + "/analyze", {
        data: variant, headers: { "Content-Type": "text/plain" },
      });
      assert.equal(compiled.status(), 200);
      const model = await compiled.json();
      assert.equal(model.kind, "parallel_rc");
      const { impulse, vult } = await studioResponse(page, variant, model.kernel);
      const impulseError = Math.max(...impulse.map((sample, i) => Math.abs(sample - vult[i])));
      assert.ok(impulseError < 1e-8, String(impulseError));
      measured[capacitance] = reference.map(([frequency, gain, phase]) => {
        const actual = response(vult, frequency);
        maxGain = Math.max(maxGain, Math.abs(actual[0] - gain));
        maxPhase = Math.max(maxPhase, Math.abs(actual[1] - phase));
        return actual;
      });
    }
    assert.ok(maxGain < 0.1 && maxPhase < 1, `${maxGain} dB, ${maxPhase}°`);
    assert.ok(measured["3300p"].some(([gain, phase], i) =>
      Math.abs(gain - measured["6600p"][i][0]) > 0.1 && Math.abs(phase - measured["6600p"][i][1]) > 1));
    console.log(`Korg branch: maximum ngspice error ${maxGain.toExponential(3)} dB, ${maxPhase.toExponential(3)}°`);
    await page.locator("#audit-open").check();
    await page.waitForFunction(() => [...document.querySelectorAll("#audit-terminals li")]
      .filter(row => row.textContent.endsWith("· open")).length === 2);
    assert.ok(await page.locator("#audit-simulate").isHidden());
    await page.goto(url + "/workbench");
    const rlcSample = await page.request.get(url + "/examples/series_rlc.pdf");
    assert.equal(rlcSample.status(), 200);
    assert.deepEqual(await rlcSample.body(), fs.readFileSync("fixtures/kicad/series_rlc.pdf"));
    const sallenSample = await page.request.get(url + "/examples/sallen_key.pdf");
    assert.equal(sallenSample.status(), 200);
    assert.deepEqual(await sallenSample.body(), fs.readFileSync("fixtures/kicad/sallen_key.pdf"));
    for (const [fixtureName, title, filename] of [
      ["examples/diode_clipper.cir", "Static diode network", "diode_network.vult"],
      ["examples/loaded_rc.cir", "Two-stage RC ladder", "rc_ladder.vult"],
      ["examples/loaded_rc_multipage.pdf", "Two-stage RC ladder", "rc_ladder.vult"],
      ["examples/series_rlc.cir", "Series RLC low-pass", "rlc_low_pass.vult"],
      ["examples/series_rlc_band_pass.cir", "Series RLC band-pass", "rlc_band_pass.vult"],
      ["examples/series_rlc_high_pass.cir", "Series RLC high-pass", "rlc_high_pass.vult"],
      ["fixtures/kicad/series_rlc.pdf", "Series RLC low-pass", "rlc_low_pass.vult"],
      ["examples/sallen_key.cir", "Unity-gain Sallen-Key low-pass", "sallen_key.vult"],
      ["fixtures/kicad/sallen_key.pdf", "Unity-gain Sallen-Key low-pass", "sallen_key.vult"],
    ]) {
      await page.locator("input[type=file]").setInputFiles(fixtureName);
      const analyzed = page.waitForResponse(res => res.url() === url + "/analyze");
      await page.getByRole("button", { name: "Generate model" }).click();
      assert.equal((await analyzed).status(), 200);
      await page.getByText(title, { exact: true }).waitFor();
      const play = page.getByRole("button", { name: "Play test signal" });
      await play.click();
      const stop = page.getByRole("button", { name: "Stop", exact: true });
      await stop.waitFor();
      assert.equal(await page.evaluate(() => audio.state), "running");
      await stop.click();
      await play.waitFor();
      const ended = page.waitForEvent("download");
      await page.getByRole("link", { name: "Export Vult" }).click();
      assert.equal((await ended).suggestedFilename(), filename);
    }
    await page.locator("input[type=file]").setInputFiles({
      name: "scan.pdf", mimeType: "application/pdf", buffer: Buffer.from(scan_pdf, "base64"),
    });
    await page.getByRole("button", { name: "Generate model" }).click();
    await page.locator("#status").getByText(/Image-based schematic content needs review/).waitFor();
    await page.locator("#pdf-pages").getByText("Page 1 · Raster image", { exact: true }).waitFor();
    await page.waitForFunction(() => document.querySelector("#pdf-review img").naturalWidth > 0);
    assert.ok(await page.getByRole("link", { name: "Export Vult" }).isHidden());
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });

/* A partially read RLC must be reviewable, never silently completed. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {chromium}=require(process.env.PLAYWRIGHT_PACKAGE || "playwright");
const [url,file,baseline,broken]=process.argv.slice(2);
assert.ok(["127.0.0.1","localhost","[::1]"].includes(new URL(url).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH || "/usr/bin/chromium"});
  try {
    const page=await browser.newPage({acceptDownloads:true});
    page.setDefaultTimeout(40000);
    const errors=[];
    page.on("pageerror",err=>errors.push(err.message));
    await page.goto(url);
    async function openScan(file){
      await page.locator("#file").setInputFiles(file);
      await page.locator("#pdf-pages").getByText("Page 1 · Raster image",{exact:true}).waitFor({state:"attached"});
      await page.locator("#pdf-details-label").click();
      const pending=page.waitForResponse(resp=>resp.url().endsWith("/raster-proposal"));
      await page.locator("#proposal-auto").click();
      return pending;
    }
    assert.equal((await openScan(file)).status(),200);
    const exportButton=page.locator("#proposal-export");
    const confirm=page.locator("#proposal-confirm");
    await exportButton.waitFor();
    const rDanger=page.getByLabel("R Reference",{exact:true});
    assert.equal(await rDanger.inputValue(),file.endsWith(".jpeg")?"":"R1");
    assert.equal(await page.locator("#proposal-overlay polyline").count(),6);
    const next=page.getByRole("button",{name:"Go to next label"});
    await next.click();
    const first=await page.evaluate(()=>document.activeElement.labels[0].textContent.trim());
    assert.match(first,/R (Value|Reference)/);
    const crop=page.getByRole("img",{name:"Magnified OCR crop, rotated to read"});
    await crop.waitFor();
    assert.ok((await crop.evaluate(el=>el.width>0 && el.height>0)));
    await confirm.check();
    assert.ok(await exportButton.isDisabled());
    for(const [label,value] of [
      ["R Reference","R1"],["R Value","300"],["L Reference","L1"],["L Value","100m"],
      ["C Reference","C1"],["C Value","100n"]
    ])await page.getByLabel(label,{exact:true}).fill(value);
    assert.ok(await exportButton.isDisabled());
    assert.ok(await next.isHidden());
    await confirm.check();
    const pending=page.waitForEvent("download");
    await exportButton.click();
    const download=await pending;
    assert.equal(download.suggestedFilename(),"reviewed_rlc.vult");
    assert.deepEqual(fs.readFileSync(await download.path()),fs.readFileSync(baseline));
    assert.equal((await openScan(broken)).status(),422);
    assert.ok(await exportButton.isHidden());
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({browser:browser.version(),file:file.split("/").at(-1),routes:6,
      confidently_read:false,rotated_crop:true,confirmed_vult_matches_spice:true,joined_inductor_blocked:true}));
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});

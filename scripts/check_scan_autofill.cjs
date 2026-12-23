/* Compare approved scan export with the independent vector/native baseline. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {chromium}=require(process.env.PLAYWRIGHT_PACKAGE || "playwright");
const [url,file,baseline]=process.argv.slice(2);
assert.ok(["127.0.0.1","localhost","[::1]"].includes(new URL(url).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH || "/usr/bin/chromium"});
  try {
    const page=await browser.newPage({acceptDownloads:true});
    page.setDefaultTimeout(50000);
    const errors=[];
    page.on("pageerror",err=>errors.push(err.message));
    await page.goto(url);
    await page.locator("#file").setInputFiles(file);
    await page.locator("#pdf-pages").getByText("Page 1 · Raster image",{exact:true}).waitFor({state:"attached"});
    await page.locator("#pdf-details-label").click();
    await page.locator("#proposal-auto").click();
    const r=page.getByLabel("R Value",{exact:true});
    const c=page.getByLabel("C Value",{exact:true});
    await r.waitFor();
    assert.equal(await r.inputValue(),"10k");
    assert.equal(await c.inputValue(),"100n");
    assert.equal(await page.locator("#proposal-overlay polyline").count(),4);
    const exportButton=page.locator("#proposal-export");
    assert.ok(await exportButton.isDisabled());
    await page.locator("#proposal-confirm").check();
    const pending=page.waitForEvent("download");
    await exportButton.click();
    const download=await pending;
    assert.deepEqual(fs.readFileSync(await download.path()),fs.readFileSync(baseline));
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({browser:browser.version(),file:file.split("/").at(-1),r:"10k",c:"100n",
      routes:4,confirmed:true,vult_matches_spice:true}));
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});

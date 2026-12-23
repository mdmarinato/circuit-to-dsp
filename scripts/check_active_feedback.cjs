/* Read-only raster active-circuit feedback evidence in the real Studio. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {chromium}=require(process.env.PLAYWRIGHT_PACKAGE || "playwright");
const [url,normal,swapped]=process.argv.slice(2);
assert.ok(["127.0.0.1","localhost","[::1]"].includes(new URL(url).hostname));
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH || "/usr/bin/chromium"});
  try{
    const page=await browser.newPage();
    page.setDefaultTimeout(30000);
    const errors=[];
    page.on("pageerror",err=>errors.push(err.message));
    await page.goto(url);
    const inspect=async(file, expected)=>{
      await page.locator("#file").setInputFiles(file);
      const button=page.locator("#inspect-upload");
      await button.waitFor();
      const pending=page.waitForResponse(resp=>resp.url().includes("/schematic-review?"));
      await button.click();
      const result=await pending;
      assert.equal(result.status(),200);
      const summary=page.locator("#inspection-summary");
      await summary.getByText(expected==="inverting"?/to − \(inverting\)/:/to \+ \(non-inverting\)/).waitFor();
      assert.match(await summary.textContent(),/simulation is unchanged/);
      assert.ok(await page.locator("[data-feedback-witness=true]").isVisible());
      const denied=await page.request.post(new URL("convert",url).href,{
        data:fs.readFileSync(file),headers:{"Content-Type":file.endsWith(".pdf")?"application/pdf":"image/jpeg"}
      });
      assert.equal(denied.status(),422);
    };
    await inspect(normal,"inverting");
    await inspect(swapped,"noninverting");
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({browser:browser.version(),form:normal.split(".").at(-1),
      normal:"inverting",swapped:"noninverting",read_only:true}));
  }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});

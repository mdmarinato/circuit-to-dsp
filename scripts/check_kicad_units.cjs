/* Real KiCad XML intake, original value evidence and downloaded Vult. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
const [address,fixtureDir,out]=process.argv.slice(2);
const url=new URL(address);
assert.equal(url.hostname,"127.0.0.1");

(async()=>{
  const browser=await launchFactoryBrowser();
  try{
    const page=await browser.newPage({acceptDownloads:true});
    page.setDefaultTimeout(9000);
    const conversions=[],errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    page.on("request",r=>{if(new URL(r.url()).pathname.endsWith("/convert"))conversions.push(r.postData());});
    await page.goto(url.href);
    const upload=name=>page.locator("#file").setInputFiles(path.join(fixtureDir,name+".xml"));
    let validated=0;
    for(const [name,label,value] of [["mega","1M",1000000],["milli","1m",.001],["embedded","2M2",2200000]]){
      await upload(name);
      await page.locator("#current").getByText(name+".xml",{exact:true}).waitFor();
      await page.locator("#msg").getByText(/Ready to listen/).waitFor();
      assert.match(await page.locator("#import-native-topology").textContent(), /exclusions may be absent.*SPICE export/);
      const row=await page.locator("#graph-sources [data-c=R1]").textContent();
      assert.match(row,/KiCad XML/);
      assert.ok(row.includes("KiCad value "+label));
      const deck=conversions.at(-1);
      assert.ok(deck, "Studio must request Vult automatically");
      const fields=deck.split("\n").find(l=>l.startsWith("R1 ")).split(" ");
      assert.equal(Number(fields.at(-1)),value);
      const pending=page.waitForEvent("download");
      await page.locator("#download-vult").click();
      const file=await pending;
      const bytes=fs.readFileSync(await file.path());
      assert.equal(bytes.toString(),await page.locator("#vult").textContent());
      fs.writeFileSync(path.join(out,name+".vult"),bytes);
      validated++;
    }
    const prior=await page.locator("#current").textContent(), count=conversions.length;
    await upload("mismatched-unit");
    await page.locator("#msg").getByText(/R1: Use one finite and positive literal passive value/).waitFor();
    assert.equal(await page.locator("#current").textContent(),prior);
    assert.equal(conversions.length,count);
    await upload("excluded-explicit");
    await page.locator("#msg").getByText(/C1 declares a simulation exclusion/).waitFor();
    assert.equal(await page.locator("#current").textContent(),prior);
    assert.equal(conversions.length,count);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({mount:url.pathname,browser:browser.version(),validated,invalid_retained_previous:true,explicit_exclusion_retained_previous:true,xml_scope_warning:true}));
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

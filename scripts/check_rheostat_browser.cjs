/* Real Studio import, source audit, control settings and Vult downloads. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
const [url,fixtures,output]=process.argv.slice(2);
const base=new URL(url);
assert.ok(base.hostname==="127.0.0.1");
const usePlayback=process.env.C2DSP_BROWSER!=="firefox";
const nativeNames=["rc_ladder_rheostat_series","rc_ladder_rheostat_load"];

(async()=>{
  const browser=await launchFactoryBrowser();
  try{
    const page=await browser.newPage({acceptDownloads:true});
    const errors=[], requests=[];
    page.on("pageerror",e=>errors.push(e.message));
    page.on("request",r=>{if(new URL(r.url()).pathname.endsWith("/convert"))requests.push(r.headers());});
    if(usePlayback)await page.addInitScript(()=>{
      const make=AudioContext.prototype.createScriptProcessor;
      AudioContext.prototype.createScriptProcessor=function(...args){
        const proc=make.apply(this,args);
        Object.defineProperty(proc,"onaudioprocess",{set(handler){
          proc.addEventListener("audioprocess",event=>{
            handler(event);
            const samples=event.outputBuffer.getChannelData(0);
            if(samples.some(x=>Math.abs(x)>0.001))window.testProbeProducedAudio=true;
          });
        }});
        return proc;
      };
    });
    await page.goto(url);
    page.setDefaultTimeout(12000);
    const upload=stem=>page.locator("#file").setInputFiles(path.join(fixtures,stem+".xml"));
    const download=async()=>{
      const pending=page.waitForEvent("download");
      await page.locator("#download-vult").click();
      return fs.readFileSync(await (await pending).path(),"utf8");
    };
    const ready=()=>page.locator("#msg").getByText(/Ready to listen/).waitFor();
    for(const stem of nativeNames){
      await upload(stem);
      await ready();
      const audit=await page.locator("#graph-sources").textContent();
      const series=stem.endsWith("series");
      assert.match(audit,/RV1 · KiCad XML/);
      assert.ok(audit.includes(series?"pin 1 → /IN · pin 2 → /IN · pin 3 → /STAGE":
                                      "pin 1 → /OUT · pin 2 → /GND · pin 3 → /GND"));
      assert.match(audit,series?/Wiper 2 strapped to 1/:/Wiper 2 strapped to 3/);
      assert.match(audit,/DSP control VR1 · effective resistance, 1–100%/);
      assert.doesNotMatch(audit,/PDF page|undefined/);
      const vol=page.getByRole("slider",{name:"VR1",exact:true});
      assert.equal(await vol.getAttribute("min"),"1");
      assert.equal(await vol.inputValue(),"100");
      if(usePlayback){
        await page.evaluate(()=>{window.testProbeProducedAudio=false;});
        await page.getByRole("button",{name:"Listen to circuit"}).click();
        await page.waitForFunction(()=>window.testProbeProducedAudio===true);
        await page.getByRole("button",{name:"Stop listening",exact:true}).click();
      }
      for(const percent of [1,50,100]){
        await page.getByRole("combobox",{name:"VR1 preset",exact:true}).selectOption(String(percent));
        const code=page.locator("#vult");
        await code.getByText(new RegExp("return filter_sample\\(x, "+(percent===100?"1\\.0":percent===50?"0\\.5":"0\\.01")+"\\);")).waitFor();
        const received=await download();
        assert.equal(received,await code.textContent());
        assert.equal(requests.at(-1)["x-resistance-fraction"],String(percent/100));
        fs.writeFileSync(path.join(output,`${series?"series":"load"}-${percent}.vult`),received);
      }
    }
    for(const [stem,message] of [["rc_ladder_pot_divider",/strapped to exactly one end/],
                                 ["rc_ladder_pot_open",/unconnected KiCad net/]]){
      const previous=await page.locator("#current").textContent();
      const count=requests.length;
      await upload(stem);
      await page.locator("#msg").getByText(message).waitFor();
      assert.equal(await page.locator("#current").textContent(),previous);
      assert.equal(requests.length,count);
    }
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({mount:base.pathname,browser:browser.version(),downloads:6,
      playback:usePlayback?"nonzero digital audio":"unverified; no playback attempted",
      invalid_xml_did_not_convert:2}));
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

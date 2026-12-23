/* Exercise paired diode-drive and two-reservoir-leveler exports through Studio. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const os=require("node:os");
const path=require("node:path");
const {execFileSync}=require("node:child_process");
const {createHash}=require("node:crypto");
const {launchFactoryBrowser}=require("./factory_browser.cjs");
const [url,fixture]=process.argv.slice(2);
assert.ok(["127.0.0.1","localhost","[::1]"].includes(new URL(url).hostname));
const source=fs.readFileSync(fixture);
const native=fixture.endsWith(".xml");
const leveler=fixture.endsWith("two-reservoir-leveler.cir");
const sha=x=>createHash("sha256").update(x).digest("hex");

function compare(source,dry,wet){
  assert.equal(dry.length,leveler?384044:192044);
  assert.equal(dry.length,wet.length);
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"c2d-drive-"));
  try{
    const main=path.join(dir,"main.c"), binary=path.join(dir,"drive");
    fs.writeFileSync(path.join(dir,"drive.c"),source);
    fs.writeFileSync(main,`#include <stdio.h>
#include "drive.c"
int main(void) {
  ${leveler?"Leveler state; if (!leveler_init(&state,48000)) return 1;":"DriveState state={0};"} int lo, hi;
  while ((lo=getchar())!=EOF && (hi=getchar())!=EOF) {
    const int n=lo+(hi<<8);
    const int x=n>=32768?n-65536:n;
    const unsigned y=(unsigned)(int)floor(32767*${leveler?"leveler_next":"drive_next"}(&state,x/32767.0)+0.5);
    if (putchar(y&255)==EOF || putchar((y>>8)&255)==EOF)return 1;
  }
  return 0;
}`);
    execFileSync("cc",["-std=c99","-pedantic","-Wall","-Wextra","-Werror",main,"-lm","-o",binary]);
    const native=execFileSync(binary,{input:dry.subarray(44)});
    assert.equal(native.length,wet.length-44);
    let worst=0, dryPeak=0, wetPeak=0;
    for(let i=0;i<native.length;i+=2){
      worst=Math.max(worst,Math.abs(native.readInt16LE(i)-wet.readInt16LE(i+44)));
      dryPeak=Math.max(dryPeak,Math.abs(dry.readInt16LE(i+44)));
      wetPeak=Math.max(wetPeak,Math.abs(wet.readInt16LE(i+44)));
    }
    assert.ok(worst<=1 && wetPeak>(leveler ? .15 : .4)*dryPeak && wetPeak<.99*dryPeak);
    return {worst_lsb:worst,dry_peak:dryPeak/32767,wet_peak:wetPeak/32767};
  }finally{fs.rmSync(dir,{recursive:true,force:true});}
}

(async()=>{
  const browser=await launchFactoryBrowser();
  try{
    const page=await browser.newPage({acceptDownloads:true});
    const errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    await page.goto(url);
    const upload=(name,buffer)=>page.locator("#file").setInputFiles({name,mimeType:"text/plain",buffer});
    const get=async selector=>{
      const pending=page.waitForEvent("download");
      await page.locator(selector).click();
      const file=await pending;
      return fs.readFileSync(await file.path());
    };
    await upload(native?"original-drive.xml":"original-drive.cir",source);
    await page.getByRole("heading",{name:leveler?"Generated two-reservoir leveler":"Generated diode drive"}).waitFor();
    const dryAudio=page.locator("#generated-dry-audio"), wetAudio=page.locator("#generated-synth-audio");
    assert.equal(await page.locator("#generated-dynamics-input").isVisible(),true);
    assert.ok(await page.locator("#generated-keys").isHidden());
    assert.ok(await dryAudio.evaluate(el=>el.paused));
    await dryAudio.evaluate(el=>el.play());
    await wetAudio.evaluate(el=>el.play());
    await page.waitForFunction(()=>document.getElementById("generated-synth-audio").currentTime>.04);
    assert.ok(await dryAudio.evaluate(el=>el.paused));
    const dry=await get("#generated-dry-wav"), wet=await get("#generated-synth-wav");
    const code=await get("#generated-synth-c");
    const record=JSON.parse(await get("#generated-synth-record"));
    assert.equal(record.source_sha256,sha(source));
    assert.equal(record.wav_sha256,sha(wet));
    assert.equal(record.dry_wav_sha256,sha(dry));
    assert.equal(record.c_sha256,sha(code));
    if(leveler){
      assert.ok(Math.abs(record.fast_ms-35)<1e-9);
      assert.ok(Math.abs(record.slow_ms-650)<1e-9);
    }else assert.equal(record.resistance_ohms,4700);
    assert.equal(await page.locator("#generated-bridge-netlist").isVisible(),native);
    if(native){
      const bridge=await get("#generated-bridge-netlist");
      assert.equal(record.translated_netlist_sha256,sha(bridge));
      assert.equal(record.native_topology.pin_contacts,6);
      assert.deepEqual(record.native_pin_nets,{
        D1:{"1":"/GND","2":"/OUT"},D2:{"1":"/OUT","2":"/GND"},R1:{"1":"IN","2":"/OUT"}
      });
      const translated=bridge.toString();
      assert.match(translated,/^d1 out 0 dnom$/m);
      assert.match(translated,/^d2 0 out dnom$/m);
      await page.locator("#generated-input-wav").setInputFiles({
        name:"KiCad re-audition.wav",mimeType:"audio/wav",buffer:dry
      });
      await page.locator("#generated-input-status").getByText(/Ready · KiCad re-audition/).waitFor();
      const own=JSON.parse(await get("#generated-synth-record"));
      assert.equal(own.source_sha256,record.source_sha256);
      assert.equal(own.translated_netlist_sha256,record.translated_netlist_sha256);
      assert.equal(own.scope,"static_antiparallel_shockley_local_wav");
      assert.deepEqual(await get("#generated-bridge-netlist"),bridge);
      assert.deepEqual(await get("#generated-dry-wav"),dry);
    }
    const c=compare(code,dry,wet);
    const href=await wetAudio.getAttribute("src");
    const bridgeHref=await page.locator("#generated-bridge-netlist").getAttribute("href");
    if(native){
      await upload("inconsistent-model.xml",Buffer.from(source.toString().replace(">1.8</field>",">1.6</field>")));
      await page.locator("#msg").getByText(/previous circuit remains active/i).waitFor();
      assert.equal(await page.locator("#generated-bridge-netlist").getAttribute("href"),bridgeHref);
    }else if(leveler){
      await upload("same-release.cir",Buffer.from(source.toString().replace("650k","35k")));
      await page.locator("#msg").getByText(/unsupported two-reservoir leveler/i).waitFor();
    }else{
      await upload("wrong-orientation.cir",Buffer.from(source.toString().replace("Dlo 0 out","Dlo out 0")));
      await page.locator("#msg").getByText(/unsupported diode drive/i).waitFor();
    }
    await page.locator("#generated-synth").waitFor();
    assert.equal(await wetAudio.getAttribute("src"),href);
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({profile:record.scope,format:native?"KiCad XML":"SPICE",...c}));
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const {launchFactoryBrowser}=require('./factory_browser.cjs');

const [url,nativeFilename,factoryFilename]=process.argv.slice(2);
const source=fs.readFileSync(nativeFilename), factory=fs.readFileSync(factoryFilename);
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
assert.equal(new URL(url).hostname,'127.0.0.1');

(async()=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'c2d-native-leveler-'));
  const browser=await launchFactoryBrowser();
  try{
    const context=await browser.newContext({acceptDownloads:true});
    const page=await context.newPage();
    page.setDefaultTimeout(12000);
    const errors=[];
    page.on('pageerror',err=>errors.push(err.message));
    await page.goto(url);
    const file=page.locator('#file');
    const message=page.locator('#import-status');
    const upload=(name,bytes,type)=>file.setInputFiles({name,buffer:bytes,mimeType:type});
    const blob=async selector=>{
      const bytes=await page.locator(selector).evaluate(async el=>
        Array.from(new Uint8Array(await (await fetch(el.href)).arrayBuffer())));
      return Buffer.from(bytes);
    };
    const record=async()=>JSON.parse(await blob('#generated-synth-record'));
    await upload('original.cir',factory,'text/plain');
    await message.getByText(/Two exposure paths recognized/).waitFor();
    const original=await record();
    const originalWet=await blob('#generated-synth-wav');

    await upload('actual-kicad.xml',source,'application/xml');
    await message.getByText(/KiCad leveler contacts and behavioral fields recognized/).waitFor();
    await page.getByText(/original schematic was not checked/).waitFor();
    const native=await record();
    assert.equal(native.source_sha256,sha(source));
    assert.equal(native.source_evidence_scope,'exported_xml_only');
    assert.equal(native.native_topology.pin_contacts,17);
    assert.equal(native.native_ports.in.reference,'TP1');
    assert.deepEqual(native.native_pin_nets.B7,{'1':'out','2':'0'});
    assert.equal(native.c_sha256,original.c_sha256);
    const nativeWet=await blob('#generated-synth-wav');
    assert.deepEqual(nativeWet,originalWet);
    assert.equal(native.wav_sha256,sha(nativeWet));
    assert.equal(native.dry_wav_sha256,sha(await blob('#generated-dry-wav')));
    const bridge=await blob('#generated-bridge-netlist');
    assert.equal(native.translated_netlist_sha256,sha(bridge));
    assert.notEqual(native.source_sha256,sha(bridge));
    assert(!('translated_netlist' in native));
    await page.getByText('Build a plugin locally',{exact:true}).click();
    const plugin=page.locator('#generated-plugin-circuit');
    assert.equal(await plugin.textContent(),'Download recognized leveler circuit (.cir)');
    assert.equal(await page.locator('#generated-plugin-source-sha').textContent(),sha(bridge));
    assert.match(await page.locator('#generated-plugin-command').textContent(),/--leveler.*recognized-leveler\.cir$/);
    const transfer=page.waitForEvent('download');
    await plugin.click();
    const download=await transfer;
    assert.equal(download.suggestedFilename(),'recognized-leveler.cir');
    const downloaded=fs.readFileSync(await download.path());
    assert.deepEqual(downloaded,bridge);
    fs.writeFileSync(path.join(dir,'recognized-leveler.cir'),downloaded);
    execFileSync(process.env.PYTHON||'python3',['-m','circuit2vult.memory_factory',
      path.join(dir,'recognized-leveler.cir'),path.join(dir,'leveler.c')]);
    const c=fs.readFileSync(path.join(dir,'leveler.c'));
    assert.equal(sha(c),native.c_sha256);
    execFileSync(process.env.CC||'cc',['-std=c99','-Wall','-Wextra','-Werror','-c',
      path.join(dir,'leveler.c'),'-o',path.join(dir,'leveler.o')]);
    if(process.env.C2DSP_BROWSER!=='firefox'){
      const audio=page.locator('#generated-synth-audio');
      await audio.evaluate(el=>el.play());
      await page.waitForFunction(()=>document.getElementById('generated-synth-audio').currentTime>.07);
      await audio.evaluate(el=>el.pause());
    }
    const broken=Buffer.from(source.toString('utf8').replaceAll('v=abs(v(in))','v=abs(v(out))'));
    assert(!broken.equals(source));
    await upload('invalid.xml',broken,'application/xml');
    await message.getByText(/Unsupported KiCad leveler/).waitFor();
    assert.deepEqual(await blob('#generated-synth-wav'),nativeWet);
    assert.equal((await record()).source_sha256,native.source_sha256);
    assert.deepEqual(await blob('#generated-plugin-circuit'),bridge);
    assert.deepEqual(errors,[]);
    const output=process.env.C2DSP_STUDIO_CANONICAL_OUT;
    if(output)fs.writeFileSync(output,bridge);
    console.log(`${new URL(url).pathname} KiCad XML: same WAV and C99; real canonical plugin download; rejected XML kept existing audio; browser=${process.env.C2DSP_BROWSER||'chromium'}`);
  }finally{
    await browser.close();
    fs.rmSync(dir,{recursive:true,force:true});
  }
})().catch(err=>{console.error(err);process.exitCode=1;});

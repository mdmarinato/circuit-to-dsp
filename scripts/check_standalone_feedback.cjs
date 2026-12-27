/* Standalone Circuit2DSP guard: run with C2DSP_BROWSER=chromium or firefox. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {launchFactoryBrowser}=require('./factory_browser.cjs');

(async()=>{
  const source=fs.readFileSync('fixtures/factory/sallen-key-gain.cir','utf8');
  const browser=await launchFactoryBrowser();
  try{
    const page=await browser.newPage();
    await page.goto(pathToFileURL(path.resolve('web/circuit-studio.html')).href);
    assert.equal(await page.evaluate(()=>hostedStudio),false);
    const title=page.locator('#circuit-name');
    const net=page.locator('#net');
    const status=page.locator('#import-status');
    const play=page.locator('#play');
    const previous={title:await title.textContent(), net:await net.inputValue()};
    const upload=(name,body,mime='text/plain')=>page.locator('#file').setInputFiles({name,buffer:Buffer.from(body),mimeType:mime});
    const blocked=/cannot verify imported ideal op-amp feedback.*previous circuit remains active/i;
    for(const [name,body,mime] of [
      ['nominal-6k.cir',source],
      ['undamped-20k.cir',source.replace('minus 6k','minus 20k')],
      ['unstable-22k.md','~~~spice\n'+source.replace('minus 6k','minus 22k')+'~~~\n','text/markdown'],
    ]){
      await upload(name,body,mime);
      await status.getByText(blocked).waitFor();
      assert.equal(await status.getAttribute('data-state'),'unsupported');
      assert.equal(await title.textContent(),previous.title);
      assert.equal(await net.inputValue(),previous.net);
      assert.equal(await play.getAttribute('aria-pressed'),'false');
    }
    await net.evaluate((el,text)=>{el.value=text;el.dispatchEvent(new Event('input',{bubbles:true}));},source);
    assert.match(await page.locator('#msg').textContent(),blocked);
    assert.equal(await title.textContent(),previous.title);
    assert.equal(await page.evaluate(()=>C.some(c=>c.k==='O')),false);
    assert.equal(await play.getAttribute('aria-pressed'),'false');
    await upload('valid-passive.cir', '.netlist\nR1 in out 10k\nC1 out 0 10n\n.end\n');
    await status.getByText(/browser simulation ready/i).waitFor();
    assert.equal(await title.textContent(),'valid-passive.cir');
    assert.equal(await play.getAttribute('aria-pressed'),'false');
    await page.locator('#pre').click();
    await page.locator('#library').getByRole('button',{name:/Sallen.Key/i}).click();
    assert.match(await title.textContent(),/Sallen.Key/i);
    assert.equal(await page.evaluate(()=>C.some(c=>c.k==='O')),true);
    assert.equal(await play.getAttribute('aria-pressed'),'false');
    console.log(JSON.stringify({engine:browser.browserType().name(),version:browser.version(),
      blocked:['nominal-6k','undamped-20k','unstable-22k Markdown','raw editor'],
      passive:'recognized',builtin:'Sallen-Key loaded',autoplay:false}));
  }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});

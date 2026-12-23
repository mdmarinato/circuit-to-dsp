/* Compare native-rate WAV audition from Studio against its compiled mono model, per channel. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {execFileSync}=require('node:child_process');
const {launchFactoryBrowser}=require('./factory_browser.cjs');
const [url]=process.argv.slice(2);
assert.ok(['127.0.0.1','localhost','[::1]'].includes(new URL(url).hostname));
const profiles=[
  ['feedforward-compressor','Generated feed-forward compressor','CompressorState','compressor'],
  ['two-reservoir-leveler','Generated two-reservoir leveler','Leveler','leveler']
];
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');

function wav(rate,channels){
  const frames=Math.floor(.25*rate), head=Buffer.alloc(54);
  head.write('RIFF',0);head.write('WAVEfmt ',8);head.write('JUNK',36);head.write('data',46);
  const pcm=Array.from({length:channels},()=>Buffer.alloc(2*frames));
  const data=Buffer.alloc(2*channels*frames);
  for(let i=0;i<frames;i++){
    const t=i/rate;
    // A high sustained burst charges the detector; use different histories
    // to reveal swapped channels, shared state or accidental passthrough.
    const left=t<.041||t>.17?3500:30600, right=t<.09||t>.22?2500:26000;
    for(let ch=0;ch<channels;ch++){
      const peak=ch?right:left;
      const y=Math.round(peak*Math.sin(2*Math.PI*(ch?503:773)*t));
      pcm[ch].writeInt16LE(y,2*i);
      data.writeInt16LE(y,2*(channels*i+ch));
    }
  }
  const frameBytes=2*channels;
  for(const [at,x] of [[4,46+data.length],[16,16],[24,rate],[28,rate*frameBytes],[40,1],[50,data.length]])
    head.writeUInt32LE(x,at);
  for(const [at,x] of [[20,1],[22,channels],[32,frameBytes],[34,16]])head.writeUInt16LE(x,at);
  head[44]=42;
  return {bytes:Buffer.concat([head,data]),pcm,frames};
}

(async()=>{
  const browser=await launchFactoryBrowser(), dir=fs.mkdtempSync(path.join(os.tmpdir(),'c2d-dynamics-rate-'));
  try{
    const ctx=await browser.newContext({acceptDownloads:true});
    const page=await ctx.newPage();
    page.setDefaultTimeout(12000);
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.goto(url);
    let requests=0;
    page.on('request',req=>{if(/^https?:/.test(req.url()))requests++;});
    const checks=[];
    const status=re=>page.locator('#generated-input-status').getByText(re).waitFor();
    const choose=(name,buffer)=>page.locator('#generated-input-wav').setInputFiles({name,buffer,mimeType:'audio/wav'});
    const blob=async selector=>Buffer.from(await page.locator(selector).evaluate(async a=>
      Array.from(new Uint8Array(await (await fetch(a.href)).arrayBuffer()))));
    for(const [stem,title,state,fn] of profiles){
      const name=stem+'.cir', source=fs.readFileSync(path.join(__dirname,'../fixtures/factory',name));
      await page.locator('#file').setInputFiles({name,buffer:source,mimeType:'text/plain'});
      await page.getByRole('heading',{name:title}).waitFor();
      assert.match(await page.locator('#generated-input-hint').textContent(),/44\.1, 48, or 96 kHz/);
      const [code,demo]=await Promise.all([blob('#generated-synth-c'),blob('#generated-synth-wav')]);
      assert.equal(demo.readUInt32LE(24),48000);
      fs.writeFileSync(path.join(dir,'model.c'),code);
      fs.writeFileSync(path.join(dir,'oracle.c'),`#include <stdio.h>
#include <stdlib.h>
#include "model.c"
int main(int argc, char **argv) {
  ${state} s;
  if (argc != 2 || !${fn}_init(&s,atoi(argv[1]))) return 1;
  int lo,hi;
  while ((lo=getchar())!=EOF && (hi=getchar())!=EOF) {
    const int u=lo+(hi<<8), x=u>=32768?u-65536:u;
    const unsigned y=(unsigned)(int)floor(32768*${fn}_next(&s,x/32768.0)+0.5);
    if (putchar(y&255)==EOF || putchar((y>>8)&255)==EOF) return 1;
  }
  return 0;
}
`);
      const oracle=path.join(dir,'check');
      execFileSync(process.env.CC||'cc',['-std=c99','-Wall','-Wextra','-Werror','oracle.c','-lm','-o',oracle],{cwd:dir});
      const requestsBeforeWav=requests;
      await ctx.setOffline(true);
      let lastWet;
      for(const rate of [44100,96000])for(const channels of [1,2]){
        const input=wav(rate,channels), filename=rate+'-'+channels+'.wav';
        await choose(filename,input.bytes);
        await status(new RegExp('Ready · '+filename));
        const dry=await blob('#generated-dry-wav'), wet=await blob('#generated-synth-wav');
        lastWet=wet;
        const record=JSON.parse(await blob('#generated-synth-record'));
        assert.deepEqual(dry,input.bytes);
        assert.equal(wet.readUInt16LE(22),channels);
        assert.equal(wet.readUInt32LE(24),rate);
        assert.equal(wet.readUInt32LE(28),rate*2*channels);
        assert.equal(wet.readUInt16LE(32),2*channels);
        assert.equal(wet.readUInt32LE(40),input.frames*2*channels);
        assert.equal(wet.length,44+input.frames*2*channels);
        assert.equal(record.sample_rate_hz,rate);
        assert.equal(record.duration_s,input.frames/rate);
        assert.equal(record.channels,channels);
        assert.equal(record.audio_processing,channels===2?'dual_mono':'mono');
        for(const [field,bytes] of [['dry_wav_sha256',dry],['wav_sha256',wet],['c_sha256',code],['source_sha256',source]])
          assert.equal(record[field],sha(bytes));
        let maxLsb=0;
        for(let ch=0;ch<channels;ch++){
          const opts={input:input.pcm[ch]};
          const expected=execFileSync(oracle,[String(rate)],opts);
          assert.notDeepEqual(expected,input.pcm[ch],'active processing, not pass-through');
          const wrongRate=execFileSync(oracle,['48000'],opts);
          let rateDifference=0;
          for(let i=0;i<input.frames;i++){
            const x=expected.readInt16LE(2*i);
            maxLsb=Math.max(maxLsb,Math.abs(x-wet.readInt16LE(44+2*(channels*i+ch))));
            rateDifference=Math.max(rateDifference,Math.abs(x-wrongRate.readInt16LE(2*i)));
          }
          assert.ok(rateDifference>20,'fixed 48 kHz coefficient mutant must fail');
        }
        assert.ok(maxLsb<=1,`native-rate JS/C99 discrepancy: ${maxLsb} LSB`);
        checks.push({profile:fn,rate,channels,frames_per_channel:input.frames,maxLsb});
      }
      await choose('unsupported.wav',wav(88200,2).bytes);
      await status(/44\.1, 48, or 96 kHz.*previous audio pair/);
      assert.deepEqual(await blob('#generated-synth-wav'),lastWet);
      await page.getByRole('button',{name:'Use test signal'}).click();
      await status(/Test signal restored/);
      assert.deepEqual(await blob('#generated-synth-wav'),demo);
      assert.equal(requests,requestsBeforeWav);
      await ctx.setOffline(false);
    }
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({mount:new URL(url).pathname,browser:browser.version(),checks},null,2));
  }finally{
    await browser.close();
    fs.rmSync(dir,{recursive:true,force:true});
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

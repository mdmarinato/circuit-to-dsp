/* Test aligned dry/processed A/B against the actual Studio document. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {createHash}=require('node:crypto');
const {launchFactoryBrowser}=require('./factory_browser.cjs');
const [url]=process.argv.slice(2);
const mount=new URL(url);
assert.ok(['127.0.0.1','localhost','[::1]'].includes(mount.hostname));
const fixtures=path.join(__dirname,'../fixtures/factory');
const profiles=[
  ['feedforward-compressor.cir','Generated feed-forward compressor'],
  ['two-reservoir-leveler.cir','Generated two-reservoir leveler'],
  ['antiparallel-drive.cir','Generated diode drive']
];
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');

(async()=>{
  const browser=await launchFactoryBrowser();
  try{
    const page=await browser.newPage();
    page.setDefaultTimeout(10000);
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.goto(url);
    const panel=page.getByRole('group',{name:'Compare generated audio'});
    const play=panel.getByRole('button',{name:/^(Play|Pause) comparison$/});
    const dry=panel.getByRole('button',{name:'Dry',exact:true});
    const wet=panel.getByRole('button',{name:'Processed',exact:true});
    const media=side=>page.locator(side==='dry'?'#generated-dry-audio':'#generated-synth-audio');
    const switchTo=side=>(side==='dry'?dry:wet).click();
    const chosen=side=>(side==='dry'?dry:wet).getAttribute('aria-pressed');
    const stopped=()=>page.waitForFunction(()=>['generated-dry-audio','generated-synth-audio']
      .every(id=>document.getElementById(id).paused));
    const pause=async()=>{
      if(await play.textContent()==='Pause comparison')await play.click();
      await stopped();
    };
    const playing=side=>page.waitForFunction(which=>{
      const dry=document.getElementById('generated-dry-audio');
      const wet=document.getElementById('generated-synth-audio');
      const [current,other]=which==='dry'?[dry,wet]:[wet,dry];
      return !current.paused && other.paused;
    },side);
    const ready=()=>page.waitForFunction(()=>['generated-dry-audio','generated-synth-audio']
      .every(id=>document.getElementById(id).readyState>=1));
    const upload=name=>page.locator('#file').setInputFiles(path.join(fixtures,name));
    const blob=async selector=>Buffer.from(await page.locator(selector).evaluate(async a=>
      Array.from(new Uint8Array(await (await fetch(a.href)).arrayBuffer()))));
    const status=re=>panel.locator('#generated-ab-status').getByText(re).waitFor();

    await page.evaluate(()=>{
      const play=HTMLMediaElement.prototype.play;
      window.generatedABCalls=[];
      window.heldGeneratedAB=[];
      HTMLMediaElement.prototype.play=function(){
        if(!['generated-dry-audio','generated-synth-audio'].includes(this.id))return play.call(this);
        window.generatedABCalls.push({id:this.id,time:this.currentTime,
          otherPaused:document.getElementById(this.id==='generated-dry-audio'?
            'generated-synth-audio':'generated-dry-audio').paused});
        if(window.holdGeneratedAB!=='before' && window.holdGeneratedAB!=='after')return play.call(this);
        if(window.holdGeneratedAB==='after')play.call(this).catch(()=>{});
        window.holdGeneratedAB=false;
        return new Promise((resolve,reject)=>window.heldGeneratedAB.push({resolve,reject}));
      };
    });
    const hold=mode=>page.evaluate(mode=>{window.holdGeneratedAB=mode;},mode);
    const waitForHeld=count=>page.waitForFunction(count=>window.heldGeneratedAB.length===count,count);
    const settle=(mode,index)=>page.evaluate(([mode,index])=>{
      const request=window.heldGeneratedAB[index];
      if(mode==='resolve')request.resolve();
      else request.reject(new DOMException('Test-rejected play','AbortError'));
    },[mode,index]);

    for(const [name,title] of profiles){
      await upload(name);
      await page.getByRole('heading',{name:title}).waitFor();
      await panel.waitFor();
      await ready();
      assert.equal(await chosen('dry'),'true');
      assert.equal(await chosen('wet'),'false');
      assert.equal(await play.textContent(),'Play comparison');
      assert.ok(await media('dry').getAttribute('controls')!==null);
      assert.ok(await media('wet').getAttribute('controls')!==null);
      await stopped();

      if(name===profiles[0][0]){
        // Native keyboard order and focus stay intact while the button
        // changes its accessible Play/Pause name. Held Enter must not
        // turn a play gesture into a sequence of alternating restarts.
        await dry.focus();
        await page.keyboard.press('Tab');
        assert.ok(await wet.evaluate(el=>el===document.activeElement));
        await page.keyboard.press('Enter');
        assert.equal(await chosen('wet'),'true');
        await page.keyboard.press('Tab');
        assert.ok(await play.evaluate(el=>el===document.activeElement));
        await page.keyboard.down('Enter');
        await playing('wet');
        const starts=await page.evaluate(()=>window.generatedABCalls.length);
        await page.keyboard.down('Enter');
        await page.keyboard.down('Enter');
        await page.keyboard.up('Enter');
        assert.equal(await page.evaluate(()=>window.generatedABCalls.length),starts,
          'held Enter must not toggle playback again');
        assert.equal(await play.textContent(),'Pause comparison');
        assert.ok(await play.evaluate(el=>el===document.activeElement &&
          getComputedStyle(el).outlineStyle!=='none'));
        await page.keyboard.press('Space');
        await stopped();
        assert.equal(await play.textContent(),'Play comparison');
        await switchTo('dry');
      }

      // Starting from a manually chosen position should carry across the
      // A/B switch, and the opposite player must already be paused at play().
      await media('dry').evaluate(el=>{el.currentTime=.31;});
      await play.click();
      await playing('dry');
      if(process.env.C2DSP_BROWSER!=='firefox')
        await page.waitForFunction(()=>document.getElementById('generated-dry-audio').currentTime>.35);
      // Click and record the previously playing head in the same task.
      const aligned=await page.evaluate(()=>{
        const time=document.getElementById('generated-dry-audio').currentTime;
        document.getElementById('generated-ab-wet').click();
        return {time,call:window.generatedABCalls.at(-1)};
      });
      assert.equal(aligned.call.id,'generated-synth-audio');
      assert.equal(aligned.call.otherPaused,true);
      assert.ok(Math.abs(aligned.call.time-aligned.time)<.020,JSON.stringify(aligned));
      await playing('wet');
      assert.equal(await chosen('wet'),'true');
      await play.click();
      await stopped();
      const paused=await media('wet').evaluate(el=>el.currentTime);
      await switchTo('dry');
      await stopped();
      await page.waitForFunction(time=>{
        const audio=document.getElementById('generated-dry-audio');
        return !audio.seeking && Math.abs(time-audio.currentTime)<.020;
      },paused);
    }

    // Compare a local 96 kHz stereo take, including exact Dry/Wet bytes and
    // conversion record provenance after transport changes.
    await upload(profiles[0][0]);
    await page.getByRole('heading',{name:profiles[0][1]}).waitFor();
    const frames=192000, rate=96000, user=Buffer.alloc(44+4*frames);
    user.write('RIFF',0);user.write('WAVEfmt ',8);user.write('data',36);
    for(const [at,value] of [[4,user.length-8],[16,16],[24,rate],[28,rate*4],[40,frames*4]])
      user.writeUInt32LE(value,at);
    for(const [at,value] of [[20,1],[22,2],[32,4],[34,16]])user.writeUInt16LE(value,at);
    for(let i=0;i<frames;i++){
      user.writeInt16LE(Math.round(30000*Math.sin(i*.1)),44+4*i);
      user.writeInt16LE(Math.round(12000*Math.sin(i*.04)),46+4*i);
    }
    await page.locator('#generated-input-wav').setInputFiles({name:'take.wav',mimeType:'audio/wav',buffer:user});
    await page.locator('#generated-input-status').getByText(/Ready · take/).waitFor();
    await ready();
    const initialWet=await blob('#generated-synth-wav');
    await play.click();
    await playing('dry');
    await switchTo('wet');
    await playing('wet');
    await pause();
    assert.deepEqual(await blob('#generated-dry-wav'),user);
    assert.deepEqual(await blob('#generated-synth-wav'),initialWet);
    const record=JSON.parse(await blob('#generated-synth-record'));
    assert.equal(record.dry_wav_sha256,sha(user));
    assert.equal(record.wav_sha256,sha(initialWet));
    assert.equal(record.sample_rate_hz,rate);

    // Browser may report a decoder/sink error after play() settled. Use a
    // deliberately invalid Blob for the element only; downloads stay intact.
    await play.click();
    await playing('wet');
    const badUrl=await media('wet').evaluate(async el=>{
      await el.play();
      const url=URL.createObjectURL(new Blob(['not a WAV'],{type:'audio/wav'}));
      el.src=url;
      el.load();
      return url;
    });
    await page.waitForFunction(()=>!!document.getElementById('generated-synth-audio').error);
    await status(/Playback failed.*download the WAV/);
    await stopped();
    assert.equal(await play.textContent(),'Play comparison');
    assert.deepEqual(await blob('#generated-synth-wav'),initialWet);
    await play.click();
    await playing('wet');
    await page.waitForFunction(()=>document.getElementById('generated-synth-audio').currentTime>.03);
    assert.equal(await media('wet').getAttribute('src'),
      await page.locator('#generated-synth-wav').getAttribute('href'));
    assert.equal(await panel.locator('#generated-ab-status').textContent(),'');
    await page.evaluate(url=>URL.revokeObjectURL(url),badUrl);
    const lateOtherSide=await page.evaluate(async()=>{
      const dry=document.getElementById('generated-dry-audio');
      const wet=document.getElementById('generated-synth-audio');
      const download=document.getElementById('generated-dry-wav').href;
      wet.currentTime=.2;
      const error=new Promise(resolve=>dry.addEventListener('error',resolve,{once:true}));
      const broken=URL.createObjectURL(new Blob(['not a WAV'],{type:'audio/wav'}));
      dry.src=broken;
      dry.load();
      await error;
      const state={wetPaused:wet.paused,status:document.getElementById('generated-ab-status').textContent};
      dry.src=download;
      dry.load();
      URL.revokeObjectURL(broken);
      return state;
    });
    assert.deepEqual(lateOtherSide,{wetPaused:false,status:''});
    await pause();
    await ready();

    // Failure and explicit retry.
    await hold('before');
    await play.click();
    await waitForHeld(1);
    await settle('reject',0);
    await status(/Could not start playback/);
    await stopped();
    await play.click();
    await playing('wet');
    await pause();

    // A delayed 'play()' settlement must never win over Pause or a rapid
    // Dry/Processed switch, even if the media really started before settle.
    await hold('after');
    await play.click();
    await waitForHeld(2);
    await playing('wet');
    await pause();
    await stopped();
    await settle('resolve',1);
    assert.equal(await play.textContent(),'Play comparison');
    await hold('before');
    await play.click();
    await waitForHeld(3);
    await switchTo('dry');
    await playing('dry');
    await settle('reject',2);
    assert.equal(await panel.locator('#generated-ab-status').textContent(),'');
    assert.equal(await chosen('dry'),'true');
    await pause();

    // Native media play uses the same coordination, including superseding
    // an outstanding custom play. An external Studio reference also stops it.
    await hold('before');
    await play.click();
    await waitForHeld(4);
    await media('wet').evaluate(el=>el.play());
    await playing('wet');
    await settle('reject',3);
    assert.equal(await chosen('wet'),'true');
    assert.equal(await panel.locator('#generated-ab-status').textContent(),'');
    await pause();
    await hold('after');
    await play.click();
    await waitForHeld(5);
    await playing('wet');
    await page.evaluate(async()=>{
      const audio=document.querySelector('#reference-result audio');
      audio.src=document.querySelector('#generated-dry-audio').src;
      await audio.play();
    });
    await stopped();
    await settle('resolve',4);
    assert.equal(await play.textContent(),'Play comparison');
    assert.equal(await page.locator('#reference-result audio').evaluate(el=>el.paused),false);
    await page.locator('#reference-result audio').evaluate(el=>{el.pause();el.removeAttribute('src');el.load();});

    // Replacing the source must invalidate ownership and the delayed request.
    await hold('after');
    await play.click();
    await waitForHeld(6);
    await playing('wet');
    await upload('schmitt-oscillator.cir');
    await page.getByRole('heading',{name:'Generated Schmitt oscillator'}).waitFor();
    await panel.waitFor({state:'hidden'});
    await settle('reject',5);
    await stopped();
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({mount:mount.pathname,browser:browser.version(),profiles:profiles.length,
      aligned:true,localTakeNativeRate:rate,lateRequestsExercised:6},null,2));
  }finally{
    await browser.close();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});

const assert=require("node:assert/strict");
const fs=require("node:fs");

module.exports=async function checkMusic(browser, url) {
  const page=await browser.newPage({viewport:{width:320,height:760}});
  const errors=[], posts=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",r=>{if(r.method()==="POST") posts.push(r.url());});
  page.setDefaultTimeout(25000);
  try {
    await page.goto(url+"/");
    await require("./check_groove.cjs")(page);
    await page.click("#perform");
    async function start(){
      await page.click("#music-start");
      await page.waitForFunction(()=>!document.querySelector("#music-record").disabled);
    }
    await page.selectOption("#drums","off");
    await page.selectOption("#part","drums");
    assert.equal(await page.inputValue("#drums"),"break");
    assert.ok(await page.locator('#drums option[value="off"]').evaluate(option=>option.disabled));
    await page.selectOption("#drums","house");
    await page.selectOption("#drum-route","parallel");
    await start();
    assert.equal(await page.getAttribute("#music","data-engine"),"worklet");
    await page.selectOption("#part","bass");
    for(const selector of ["#drums","#drum-route","#kit"]) assert.ok(await page.isDisabled(selector));
    assert.match(await page.innerText("#music-tip"),/drums are muted/);
    assert.ok(await page.isEnabled("#music-record"));
    await page.click("#music-record");
    await page.selectOption("#choose-b","rlc-band-pass");
    assert.equal(await page.getAttribute("#hear-b","aria-pressed"),"true");
    assert.match(await page.innerText("#music-route"),/B · Series RLC band-pass/);
    await page.waitForFunction(()=>["trace-a","trace-b","music-trace"].every(id=>
      document.getElementById(id).getContext("2d").getImageData(0,0,480,76).data.some(x=>x)));
    await page.click("#hear-a");
    assert.equal(await page.getAttribute("#hear-a","aria-pressed"),"true");
    await page.click("#hear-b");
    await page.click("#music-bypass");
    assert.equal(await page.innerText("#music-route"),"Original input");
    await page.click("#hear-a");
    assert.equal(await page.getAttribute("#music-bypass","aria-pressed"),"false");
    assert.equal(await page.getAttribute("#music-record","aria-pressed"),"true");
    await page.waitForTimeout(600);
    await page.click("#music-stop");
    const downloading=page.waitForEvent("download");
    await page.click("#music-save");
    const wav=fs.readFileSync(await (await downloading).path());
    assert.equal(wav.toString("ascii",0,4),"RIFF");
    assert.equal(wav.readUInt32LE(24),48000);
    assert.equal(wav.readUInt16LE(22),1);
    assert.ok(wav.subarray(44).some(v=>v));
    await page.locator("#music-effects summary").press("Enter");
    await page.selectOption("#channels","2");
    await page.selectOption("#wav-rate","44100");
    await page.selectOption("#fx1","opamp");
    await page.selectOption("#fx2","echo");
    await page.click("#store-preset");
    await page.selectOption("#part","band");
    assert.ok(await page.isEnabled("#drums"));
    await page.selectOption("#drums","off");
    await page.click("#recall-preset");
    assert.equal(await page.inputValue("#drums"),"house");
    assert.equal(await page.inputValue("#part"),"bass");
    assert.ok(await page.isDisabled("#kit"));
    await page.selectOption("#part","drums");
    assert.ok(await page.isEnabled("#kit"));
    assert.equal(await page.inputValue("#drum-route"),"parallel");
    await page.selectOption("#drum-route","send");
    await start();
    await page.click("#music-record");
    await page.click("#pre");
    await page.click('[data-id="rc-high-pass"]');
    await page.waitForFunction(()=>document.querySelector("#current").textContent==="RC high-pass");
    assert.equal(await page.getAttribute("#music-record","aria-pressed"),"true");
    await page.click("#music-bypass");
    assert.equal(await page.innerText("#music-bypass"),"Hear circuit");
    await page.click("#music-bypass");
    await page.waitForTimeout(850);
    await page.click("#music-stop");
    const stereo=page.waitForEvent("download");
    await page.click("#music-save");
    const bytes=fs.readFileSync(await (await stereo).path());
    assert.equal(bytes.readUInt32LE(24),44100);
    assert.equal(bytes.readUInt16LE(22),2);
    assert.ok(bytes.readUInt32LE(40)>44100*2);
    let spatial=false;
    for (let pos=44;pos+3<bytes.length;pos+=4)
      if (bytes.readInt16LE(pos)!==bytes.readInt16LE(pos+2)) spatial=true;
    assert.ok(spatial,"independent delay taps");
    await page.selectOption("#channels","1");
    await page.selectOption("#fx1","off");
    await page.selectOption("#fx2","off");
    posts.length=0;
    await page.selectOption("#music-mode","file");
    for(const selector of ["#groove-row","#part","#tempo",".beat-meter"]) assert.ok(await page.isHidden(selector));
    await page.setInputFiles("#music-file",{name:"riff.wav",mimeType:"audio/wav",buffer:wav});
    await page.check("#music-loop");
    await start();
    await page.waitForTimeout(150);
    assert.equal(await page.innerText("#music-status"),"Playing.");
    await page.selectOption("#music-mode","keys");
    assert.ok(await page.isDisabled("#music-stop"));
    await page.evaluate(()=>{
      window.portMock={id:"p1",name:"Test keys"};
      Object.defineProperty(navigator,"requestMIDIAccess",{value:async options=>{
        if (options.sysex!==false) throw Error("Unexpected MIDI permission");
        return {inputs:new Map([["p1",portMock]])};
      }});
      navigator.mediaDevices.getUserMedia=async()=>{
        const ctx=window.testAudio=new AudioContext();
        const stream=ctx.createMediaStreamDestination(), voice=ctx.createOscillator();
        voice.connect(stream);
        voice.start();
        window.trackMock=stream.stream.getAudioTracks()[0];
        return stream.stream;
      };
    });
    await page.click("#music-midi");
    await start();
    const c=page.locator("#piano button").first();
    await page.keyboard.down("a");
    assert.equal(await c.getAttribute("aria-pressed"),"true");
    await page.keyboard.up("a");
    assert.equal(await c.getAttribute("aria-pressed"),"false");
    const dispatch=data=>page.evaluate(data=>portMock.onmidimessage({data}),data);
    await dispatch([176,1,0]);
    assert.equal(await page.inputValue("#wet"),"0");
    await dispatch([176,1,127]);
    await dispatch([144,60,120]);
    await dispatch([224,100,82]);
    assert.equal(await c.getAttribute("aria-pressed"),"true");
    await dispatch([176,123,0]);
    assert.equal(await c.getAttribute("aria-pressed"),"false");
    await page.selectOption("#music-mode","line");
    assert.equal(await page.evaluate(()=>portMock.onmidimessage),null);
    await start();
    assert.equal(await page.evaluate(()=>trackMock.readyState),"live");
    await page.click("#music-close");
    assert.equal(await page.evaluate(()=>trackMock.readyState),"ended");
    await page.evaluate(()=>testAudio.close());
    assert.deepEqual(posts,[]);
    const result=await page.evaluate(()=>{
      // At 10 kHz the third harmonic folds to 18 kHz in a 48 kHz session.
      function measure(f) {
        const x=Array.from({length:1008},(_,i)=>f(Math.sin(i*Math.PI*5/12))).slice(48);
        function amplitude(k) {
          let a=0,b=0;
          x.forEach((v,i)=>{a+=v*Math.cos(i*Math.PI*k/24);b+=v*Math.sin(i*Math.PI*k/24);});
          return Math.hypot(a,b)*2/x.length;
        }
        return [amplitude(10),amplitude(18)];
      }
      const clip=x=>Math.tanh(3*x), up=oversample2x(clip);
      const drive=liveModels.drive, values=drive.controls.map(c=>c[5]);
      const v=()=>drive.sample(drive.init(),.02,values,1);
      const nominal=v();
      values[3]=70;
      const hot=v();
      values[4]=2;
      return {raw:measure(clip),filtered:measure(x=>up.sample(x)),nominal,hot,doubled:v()};
    });
    assert.ok(result.filtered[1]<result.raw[1]*.4,JSON.stringify(result));
    assert.ok(result.filtered[0]>result.raw[0]*.90);
    assert.ok(result.hot<result.nominal && Math.abs(result.doubled-2*result.hot)<1e-6);
    assert.deepEqual(errors,[]);
    await require("./check_editor.cjs")(page);
    console.log("Music controls, local WAV, simulated MIDI and audio input passed",result);
  } finally {await page.close();}
};

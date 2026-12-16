const assert=require("node:assert/strict");
const fs=require("node:fs");

module.exports=async function checkMusic(browser, url) {
  const page=await browser.newPage({viewport:{width:320,height:760}});
  const errors=[], posts=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("request",r=>{if(r.method()==="POST") posts.push(r.url());});
  page.setDefaultTimeout(10000);
  try {
    await page.goto(url+"/");
    await page.click("#perform");
    async function start(){
      await page.click("#music-start");
      await page.waitForFunction(()=>!document.querySelector("#music-record").disabled);
    }
    await start();
    await page.click("#music-record");
    await page.waitForTimeout(600);
    await page.click("#music-stop");
    const downloading=page.waitForEvent("download");
    await page.click("#music-save");
    const wav=fs.readFileSync(await (await downloading).path());
    assert.equal(wav.toString("ascii",0,4),"RIFF");
    assert.equal(wav.readUInt32LE(24),48000);
    assert.equal(wav.readUInt16LE(22),1);
    assert.ok(wav.subarray(44).some(v=>v));
    posts.length=0;
    await page.selectOption("#music-mode","file");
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
    console.log("Music controls, local WAV, simulated MIDI and audio input passed",result);
  } finally {await page.close();}
};

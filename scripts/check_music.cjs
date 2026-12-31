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
    await page.evaluate(()=>{
      window.unrequestedCapture=0;
      navigator.mediaDevices.getUserMedia=async()=>{unrequestedCapture++;throw new DOMException("Unexpected capture","NotAllowedError");};
    });
    await page.click("#probe-mic-aux");
    assert.equal(await page.inputValue("#music-mode"),"line");
    assert.ok(await page.isVisible("#music-line-row"));
    assert.equal(await page.evaluate(()=>unrequestedCapture),0,"Opening Mic/AUX must never capture automatically");
    assert.ok(await page.isDisabled("#freeze-traces"));
    for(const id of ["trace-a","trace-b","music-trace-a","music-trace-b"])
      assert.equal(await page.locator("#"+id).count(),1,"Comparison and music need separate canvases");
    async function start(){
      await page.click("#music-start");
      await page.waitForFunction(()=>!document.querySelector("#music-record").disabled);
    }
    await page.selectOption("#music-mode","test");
    assert.ok(await page.isVisible("#music-test-row"));
    await page.selectOption("#music-test-signal","multitone");
    await start();
    await page.waitForFunction(()=>parseFloat(document.getElementById("peak-a").textContent)>-60);
    await page.selectOption("#music-test-signal","sweep");
    assert.ok(await page.isDisabled("#music-record"));
    await page.selectOption("#music-mode","riff");
    assert.ok(await page.isHidden("#music-test-row"));
    assert.equal(await page.evaluate(()=>unrequestedCapture),0,"Local test signals must never capture input");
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
    await page.waitForFunction(()=>["peak-a","peak-b","peak-out"].every(id=>
      /\d+\.\d dBFS$/.test(document.getElementById(id).textContent)));
    assert.ok(await page.evaluate(()=>["music-trace-a","music-trace-b","music-trace"].every(id=>
      document.getElementById(id).getContext("2d").getImageData(0,0,480,76).data.some(x=>x))));
    const freeze=page.locator("#freeze-traces");
    await freeze.press("Enter");
    assert.equal(await freeze.getAttribute("aria-pressed"),"true");
    const snapshot=()=>page.evaluate(()=>["music-trace-a","music-trace-b","music-trace"].map((id,i)=>{
      const canvas=document.getElementById(id);
      const level=document.getElementById(["peak-a","peak-b","peak-out"][i]).textContent;
      return [canvas.toDataURL(),level];
    }));
    const held=await snapshot();
    const fit=page.locator("#fit-traces");
    await fit.press("Enter");
    const zoomed=await snapshot();
    assert.deepEqual(zoomed.map(x=>x[1]),held.map(x=>x[1]));
    const gain=parseInt(await page.innerText("#trace-scale"));
    assert.ok([1,2,4,8,16,32,64].includes(gain));
    if(gain>1) assert.notDeepEqual(zoomed,held);
    await fit.press("Space");
    assert.deepEqual(await snapshot(),held);
    assert.equal(await page.innerText("#trace-scale"),"1×");
    await page.click("#hear-a");
    assert.equal(await page.getAttribute("#hear-a","aria-pressed"),"true");
    await page.click("#hear-b");
    assert.deepEqual(await snapshot(),held);
    assert.equal(await page.getAttribute("#music-record","aria-pressed"),"true");
    await freeze.press("Space");
    await page.waitForFunction(previous=>document.getElementById("music-trace").toDataURL()!==previous,held[2][0]);
    assert.equal(await freeze.getAttribute("aria-pressed"),"false");
    await page.click("#music-bypass");
    assert.equal(await page.innerText("#music-route"),"Original input");
    await page.click("#hear-a");
    assert.equal(await page.getAttribute("#music-bypass","aria-pressed"),"false");
    assert.equal(await page.getAttribute("#music-record","aria-pressed"),"true");
    await page.waitForTimeout(600);
    await freeze.click();
    await page.click("#music-stop");
    assert.ok(await freeze.isDisabled());
    assert.equal(await freeze.getAttribute("aria-pressed"),"false");
    assert.equal(await page.innerText("#peak-out"),"−∞ dBFS");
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
    // A looped 1 kHz sine has a 0.5 left peak and a louder right channel.
    // The dry output meter must show the left peak before monitor gain.
    await page.selectOption("#channels","2");
    const calibration=await page.evaluate(async()=>{
      const samples=Float32Array.from({length:96},(_,i)=>(i%2?.875:.5)*Math.sin((i>>1)*Math.PI/24));
      return Array.from(new Uint8Array(await pcmWav(samples,2,48000).arrayBuffer()));
    });
    await page.setInputFiles("#music-file",{name:"stereo.wav",mimeType:"audio/wav",buffer:Buffer.from(calibration)});
    await page.click("#music-bypass");
    await start();
    await page.waitForFunction(()=>document.getElementById("peak-out").textContent==="-6.0 dBFS");
    await page.click("#music-bypass");
    await page.selectOption("#music-mode","keys");
    assert.ok(await page.isDisabled("#music-stop"));
    await page.selectOption("#channels","1");
    await page.evaluate(()=>{
      window.portMock={id:"p1",name:"Test keys"};
      window.midiRequests=[];
      Object.defineProperty(navigator,"requestMIDIAccess",{value:async options=>{
        if (options.sysex!==false) throw Error("Unexpected MIDI permission");
        return new Promise((resolve,reject)=>midiRequests.push({resolve,reject}));
      }});
    });
    await page.click("#music-midi");
    assert.ok(await page.isDisabled("#music-midi"));
    await page.evaluate(()=>document.querySelector("#music-midi").click());
    assert.equal(await page.evaluate(()=>midiRequests.length),1);
    await page.click("#music-close");
    await page.click("#perform");
    await page.evaluate(()=>{
      window.retiredMidi={inputs:new Map([["p1",portMock]])};
      midiRequests[0].resolve(retiredMidi);
    });
    assert.equal(await page.textContent("#music-midi"),"Connect MIDI");
    assert.equal(await page.evaluate(()=>typeof retiredMidi.onstatechange),"undefined");
    await page.click("#music-midi");
    await page.selectOption("#music-mode","riff");
    await page.selectOption("#music-mode","keys");
    await page.click("#music-midi");
    await page.evaluate(()=>midiRequests[1].reject(Error("stale permission error")));
    assert.ok(await page.isDisabled("#music-midi"));
    assert.match(await page.textContent("#midi-status"),/Waiting/);
    await page.evaluate(()=>midiRequests[2].resolve({inputs:new Map([["p1",portMock]])}));
    await page.getByRole("button",{name:"Disconnect MIDI"}).waitFor();
    await start();
    const c=page.locator("#piano button").first();
    await page.keyboard.down("a");
    assert.equal(await c.getAttribute("aria-pressed"),"true");
    await page.keyboard.up("a");
    assert.equal(await c.getAttribute("aria-pressed"),"false");
    await page.keyboard.down("a");
    await page.keyboard.down("Control");
    await page.keyboard.up("a");
    await page.keyboard.up("Control");
    assert.equal(await c.getAttribute("aria-pressed"),"false","release with Ctrl held");
    await page.keyboard.down("a");
    await page.evaluate(()=>{
      const input=document.createElement("input");
      input.id="held-note-input";
      document.getElementById("music").append(input);
      input.focus();
    });
    await page.keyboard.up("a");
    assert.equal(await c.getAttribute("aria-pressed"),"false","release over a text field");
    await page.keyboard.down("a");
    assert.equal(await c.getAttribute("aria-pressed"),"false","text input is not a Note On");
    await page.keyboard.up("a");
    await page.evaluate(()=>document.getElementById("held-note-input").remove());
    for (const code of ["","Unidentified"]) {
      const keyEvent=type=>page.evaluate(([type,code])=>
        document.body.dispatchEvent(new KeyboardEvent(type,{key:"a",code,bubbles:true})),[type,code]);
      await keyEvent("keydown");
      assert.equal(await c.getAttribute("aria-pressed"),"true");
      await keyEvent("keyup");
      assert.equal(await c.getAttribute("aria-pressed"),"false");
    }
    const dispatch=data=>page.evaluate(data=>portMock.onmidimessage({data}),data);
    await dispatch([176,1,0]);
    assert.equal(await page.inputValue("#wet"),"0");
    await dispatch([176,1,127]);
    await dispatch([144,60,120]);
    await dispatch([224,100,82]);
    assert.equal(await c.getAttribute("aria-pressed"),"true");
    await dispatch([176,123,0]);
    assert.equal(await c.getAttribute("aria-pressed"),"false");
    await checkMicrophone(page,start);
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
      const doubled=v();
      values[6]=2; // beta = 100
      const finite=v();
      values[5]=100;
      const degenerated=v();
      return {raw:measure(clip),filtered:measure(x=>up.sample(x)),nominal,hot,doubled,finite,degenerated};
    });
    assert.ok(result.filtered[1]<result.raw[1]*.4,JSON.stringify(result));
    assert.ok(result.filtered[0]>result.raw[0]*.90);
    assert.ok(Math.abs(result.finite/result.doubled-100/101)<1e-6);
    assert.ok(result.degenerated>0 && result.degenerated<result.finite);
    assert.ok(result.hot<result.nominal && Math.abs(result.doubled-2*result.hot)<1e-6);
    assert.deepEqual(errors,[]);
    await require("./check_editor.cjs")(page);
    console.log("Music controls, local WAV, simulated MIDI and audio input passed",result);
  } finally {await page.close();}
};

async function checkMicrophone(page,start) {
  await page.evaluate(()=>{
    // Tap the signal sent to the speakers, independently of the recorded mix.
    const connect=AudioNode.prototype.connect;
    AudioNode.prototype.connect=function(node,...args) {
      if (this.context instanceof AudioContext && node===this.context.destination) {
        window.meter=this.context.createAnalyser();
        connect.call(this,meter);
      }
      return connect.call(this,node,...args);
    };
    window.outputPeak=()=>{
      const samples=new Float32Array(meter.fftSize);
      meter.getFloatTimeDomainData(samples);
      return Math.max(...samples.map(Math.abs));
    };
    const ctx=window.testAudio=new AudioContext({sampleRate:48000});
    const source=ctx.createMediaStreamDestination(), tone=ctx.createOscillator();
    tone.connect(source);
    tone.start();
    window.requests=0;
    window.inputRequests=[];
    navigator.mediaDevices.enumerateDevices=async()=>[
      {kind:'audioinput',deviceId:'mic-test',label:'Test microphone'},
      {kind:'audioinput',deviceId:'aux-test',label:'Test USB line input'},
      {kind:'audiooutput',deviceId:'ignore-speaker',label:'Speaker'}
    ];
    navigator.mediaDevices.getUserMedia=async constraints=>{
      inputRequests.push(constraints);
      if (++requests===1) throw new DOMException("Blocked","NotAllowedError");
      const stream=source.stream.clone();
      if (requests===2) {
        window.lateTrack=stream.getAudioTracks()[0];
        return new Promise(resolve=>{window.grant=()=>resolve(stream);});
      }
      window.trackMock=stream.getAudioTracks()[0];
      return stream;
    };
  });
  const monitor=page.locator("#monitor-input");
  const enable=page.getByRole("button",{name:"Enable mic"});
  await page.selectOption("#music-mode","line");
  assert.equal(await page.evaluate(()=>portMock.onmidimessage),null);
  assert.equal(await page.evaluate(()=>requests),0);
  await page.waitForFunction(()=>document.querySelector('#audio-input-device option[value="aux-test"]'));
  assert.deepEqual(await page.locator('#audio-input-device option').evaluateAll(nodes=>nodes.map(n=>n.value)),['','mic-test','aux-test']);
  await page.selectOption('#audio-input-device','aux-test');
  assert.equal(await page.evaluate(()=>requests),0);
  assert.ok(await monitor.isDisabled());
  await enable.press("Enter");
  await page.waitForFunction(()=>document.getElementById("music-status").textContent.includes("access denied"));
  assert.deepEqual(await page.evaluate(()=>inputRequests[0].audio.deviceId),{exact:'aux-test'});
  assert.ok(await page.isDisabled("#music-record"));
  await enable.click();
  await page.waitForFunction(()=>window.grant!==undefined);
  assert.ok(await monitor.isDisabled());
  await page.click("#music-stop");
  await start();
  await page.evaluate(()=>grant());
  await page.waitForFunction(()=>lateTrack.readyState==="ended");
  assert.equal(await page.evaluate(()=>trackMock.readyState),"live");
  assert.ok(!await monitor.isChecked());
  await page.click("#music-bypass");
  await page.waitForFunction(()=>parseFloat(document.getElementById("peak-out").textContent)>-.1);
  await page.click("#music-record");
  await page.waitForTimeout(250);
  assert.equal(await page.evaluate(()=>outputPeak()),0);
  await page.click("#music-record");
  const download=page.waitForEvent("download");
  await page.click("#music-save");
  const wave=fs.readFileSync(await (await download).path());
  let peak=0;
  for (let i=44;i+1<wave.length;i+=2) peak=Math.max(peak,Math.abs(wave.readInt16LE(i)));
  assert.ok(peak>30000,"Muted monitoring must preserve the full dry recording");
  await monitor.press("Space");
  await page.waitForFunction(()=>outputPeak()>.1);
  await monitor.press("Space");
  await page.waitForFunction(()=>outputPeak()<1e-6);
  await monitor.check();
  await page.click("#store-preset");
  await page.click("#music-stop");
  assert.equal(await page.evaluate(()=>trackMock.readyState),"ended");
  assert.ok(!await monitor.isChecked());
  await start();
  await page.click("#recall-preset");
  assert.ok(!await monitor.isChecked());
  assert.ok(await page.isVisible("#mic-live"));
  await page.evaluate(()=>trackMock.dispatchEvent(new Event("ended")));
  assert.ok(await monitor.isDisabled());
  assert.ok(await page.isHidden("#mic-live"));
  assert.ok(await page.isDisabled("#music-record"));
  assert.equal(await page.evaluate(()=>trackMock.readyState),"ended");
  await start();
  const requestsBeforeChange=await page.evaluate(()=>requests);
  await page.selectOption('#audio-input-device','mic-test');
  assert.equal(await page.evaluate(()=>trackMock.readyState),"ended");
  assert.equal(await page.evaluate(()=>requests),requestsBeforeChange,"Selecting another input must not capture automatically");
  assert.ok(await monitor.isDisabled());
  await start();
  assert.deepEqual(await page.evaluate(()=>inputRequests.at(-1).audio.deviceId),{exact:'mic-test'});
  assert.ok(!await monitor.isChecked());
  await page.click("#music-close");
  assert.equal(await page.evaluate(()=>trackMock.readyState),"ended");
  await page.evaluate(()=>testAudio.close());
}

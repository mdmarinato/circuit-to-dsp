// Local performance audio stays separate from voltage measurements and validation.
// Input enumeration is permission-free. An unavailable explicit selection is
// preserved, never silently replaced by a different microphone.
function audioInputChoices(devices,selected='') {
  const seen=new Set(['default','']);
  const choices=[{label:'System default',value:''}];
  for (const d of devices) {
    if (d.kind!=='audioinput'||typeof d.deviceId!=='string'||seen.has(d.deviceId)) continue;
    seen.add(d.deviceId);
    choices.push({label:d.label||'Audio input '+choices.length,value:d.deviceId});
  }
  const unavailable=Boolean(selected)&&!choices.some(d=>d.value===selected);
  if (unavailable) choices.push({label:'Previously selected input (unavailable)',value:selected});
  return {choices,selected,unavailable};
}
function audioInputConstraints(channels,deviceId='') {
  if (![1,2].includes(channels)||typeof deviceId!=='string') throw Error('Invalid audio input.');
  return {audio:{echoCancellation:false,autoGainControl:false,noiseSuppression:false,channelCount:channels,
    ...(deviceId?{deviceId:{exact:deviceId}}:{})}};
}
function createAudioInputPicker({devices,isOpen,selected,onList,onError}) {
  let version=0;
  return {
    invalidate(){version++;},
    async refresh() {
      const request=++version;
      if(!isOpen())return;
      try {
        const media=devices();
        if(!media?.enumerateDevices)throw Error('Input listing requires HTTPS or localhost.');
        const list=await media.enumerateDevices();
        if(request!==version||!isOpen())return;
        onList(audioInputChoices(list,selected()));
      } catch(error) {
        if(request===version&&isOpen())onError(error);
      }
    }
  };
}
if (typeof module!=='undefined' && module.exports) module.exports={audioInputChoices,audioInputConstraints,createAudioInputPicker};

if (typeof window!=='undefined') window.music = (() => {
  const panel=$('#music'), mode=$('#music-mode'), message=$('#music-status'), midiStatus=$('#midi-status');
  const startButton=$('#music-start'), stopButton=$('#music-stop'), record=$('#music-record');
  const monitorInput=$('#monitor-input');
  const audioDevice=$('#audio-input-device'), audioInputStatus=$('#audio-input-status');
  const devicePicker=createAudioInputPicker({
    devices:()=>navigator.mediaDevices,
    isOpen:()=>!panel.hidden&&mode.value==='line',
    selected:()=>audioDevice.value,
    onList:({choices,selected,unavailable})=>{
      audioDevice.replaceChildren(...choices.map(d=>new Option(d.label,d.value)));
      audioDevice.value=selected;
      if (unavailable && active?.mode==='line' && active.stream && active.inputDevice===selected) stop();
      audioInputStatus.textContent=unavailable?'Selected input is unavailable. Choose another device or System default.'
        :choices.length>1?'Choose an input, then Enable mic.':'Choose System default; device names may appear after permission.';
    },
    onError:error=>{audioInputStatus.textContent=error.message;}
  });
  const refreshAudioInputs=()=>devicePicker.refresh();
  $('#refresh-audio-inputs').onclick=refreshAudioInputs;
  audioDevice.onchange=()=>{stop();audioInputStatus.textContent='Input selected. Enable mic to connect.';};
  navigator.mediaDevices?.addEventListener?.('devicechange',refreshAudioInputs);
  const save=$('#music-save'), device=$('#midi-device'), rate=48000, limit=120*rate;
  let context, active, version=0, localFile, take, recording=false, length=0;
  const midiButton=$('#music-midi');
  let midi, port, midiRequest, bend=0;
  const held=new Map(), buttons=new Map();
  const tips={
    test:'Choose a reproducible local test signal. Sine and multitone probe steady-state response; sweep, impulses and noise reveal different behavior. Press Start to listen.',
    file:'Choose or drop a browser-readable audio file up to 24 MB and 3 minutes. Choose Stereo to keep both channels.',
    line:'Choose the input device, then Enable mic requests permission. AUX is a line/audio-interface input, not automatic desktop capture. Record captures the Output mix even with monitoring off. Stop releases the input.',
    keys:'Press Start, then play the on-screen keys or use A W S E D F T G Y H U J K. MIDI uses the last held note.'
  };

  function notesOff() {
    held.clear();
    bend=0;
    for (const button of buttons.values()) button.setAttribute('aria-pressed','false');
  }
  function note(key, pitch, velocity) {
    if (active?.mode!=='keys') return;
    held.delete(key);
    if (velocity) held.set(key,{pitch,velocity});
    for (const [number,button] of buttons)
      button.setAttribute('aria-pressed',String([...held.values()].some(n=>n.pitch===number)));
    active.note=[...held.values()].at(-1);
    sendControls();
  }
  function panic() {
    notesOff();
    if (active) {active.note=null;sendControls();}
  }
  function midiMessage({data}) {
    const [status,key,value]=data, command=status&240;
    if (active?.mode!=='keys' || data.length!==3) return;
    if (command===144 || command===128)
      note((status&15)+'/'+key,key,command===144?value/127:0);
    if (command===224) bend=2*((key+128*value)-8192)/8192;
    if (command===176) {
      if (key===123 || key===120) panic();
      const id={1:'wet',7:'monitor',74:'drive'}[key];
      if (id) {
        const slider=field(id);
        slider.value=Math.round(+slider.min+value/127*(slider.max-slider.min));
        labels();
      }
    }
    sendControls();
  }
  function selectDevice() {
    if (port) port.onmidimessage=null;
    panic();
    port=midi?.inputs.get(device.value);
    if (port) port.onmidimessage=midiMessage;
    midiStatus.textContent=port?'Input connected. Start to play.':'No MIDI input. The keyboard still works.';
  }
  function devices() {
    const last=device.value;
    device.replaceChildren(...Array.from(midi.inputs.values(),p=>new Option(p.name || 'MIDI input',p.id)));
    device.hidden=!device.options.length;
    if (midi.inputs.has(last)) device.value=last;
    selectDevice();
  }
  device.onchange=selectDevice;
  function disconnect() {
    midiRequest=null;
    midiButton.disabled=false;
    if (midi) midi.onstatechange=null;
    if (port) port.onmidimessage=null;
    midi=port=null;
    device.hidden=true;
    midiStatus.textContent='';
    midiButton.textContent='Connect MIDI';
    panic();
  }
  midiButton.onclick=async()=>{
    if (midi) return disconnect();
    if (midiRequest || panel.hidden || mode.value!=='keys') return;
    const request=midiRequest={};
    midiButton.disabled=true;
    midiStatus.textContent='Waiting for MIDI permission…';
    try {
      if (!navigator.requestMIDIAccess) throw Error('Web MIDI requires a compatible browser with HTTPS or localhost.');
      const access=await navigator.requestMIDIAccess({sysex:false});
      if (midiRequest!==request || panel.hidden || mode.value!=='keys') return;
      midi=access;
      midi.onstatechange=devices;
      devices();
      midiButton.textContent='Disconnect MIDI';
    } catch (error) {
      if (midiRequest===request) midiStatus.textContent=error.message;
    } finally {
      if (midiRequest===request) {
        midiRequest=null;
        midiButton.disabled=false;
      }
    }
  };
  const keys='awsedftgyhujk';
  let whites=0;
  ['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B','C'].forEach((name,i)=>{
    const button=document.createElement('button'), pitch=60+i;
    button.type='button';
    button.textContent=keys[i].toUpperCase();
    button.setAttribute('aria-label',name+(i===12?5:4)+' · '+button.textContent);
    button.setAttribute('aria-pressed','false');
    if (name.includes('♯')) {
      button.className='sharp';
      button.style.left=(whites*12.5)+'%';
    } else whites++;
    button.onpointerdown=event=>{
      button.setPointerCapture(event.pointerId);
      note('p'+event.pointerId,pitch,1);
    };
    button.onlostpointercapture=event=>note('p'+event.pointerId,pitch,0);
    button.onkeydown=e=>{
      if (['Enter',' '].includes(e.key) && !e.repeat) note('button'+pitch,pitch,1);
    };
    button.onkeyup=button.onblur=()=>note('button'+pitch,pitch,0);
    buttons.set(pitch,button);
    $('#piano').append(button);
  });
  const computerKey=e=>'k'+(e.code && e.code!=='Unidentified' ? e.code : e.key.toLowerCase());
  window.addEventListener('keydown',e=>{
    if (active?.mode!=='keys' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target.matches('input,textarea,select,[contenteditable]')) return;
    const i=keys.indexOf(e.key.toLowerCase());
    if (i>=0) note(computerKey(e),60+i,1);
  });
  window.addEventListener('keyup',e=>{
    // A modifier or focus can change after Note On; release by physical key.
    const key=computerKey(e);
    if (held.has(key)) note(key,0,0);
  });
  window.addEventListener('blur',panic);

  const ids=['part','drums','drum-route','tempo','kit','wet','monitor','channels','wav-rate','drive','fx1','fx2'];
  const field=id=>$('#'+id);
  let takeChannels=1, serial=0, bypass=false, moduleReady;
  for (const id of ['fx1','fx2'])
    for (const [value,name] of Object.entries({off:'Off',npn:'NPN preamp',opamp:'Op-amp limiter',lowpass:'Low-pass',echo:'Stereo echo'}))
      field(id).add(new Option(name,value));
  const beats=Array.from({length:4},()=>$('.beat-meter').appendChild(document.createElement('span')));
  function labels() {
    for (const [id,unit] of Object.entries({tempo:' BPM',kit:'%',wet:'%',monitor:'%',drive:' dB'}))
      field(id+'-value').textContent=field(id).value+unit;
    const bass=$('#part').value==='bass', solo=$('#part').value==='drums';
    const drums=$('#drums');
    drums.disabled=bass;
    drums.querySelector('[value="off"]').disabled=solo;
    if (solo && drums.value==='off') drums.value='break';
    const off=bass || drums.value==='off';
    $('#kit').disabled=$('#drum-route').disabled=off;
    $('#drums-state').textContent=off || +$('#kit').value===0?'Muted':solo?'Solo':'';
    update();
  }
  const choice=$('#choose-b');
  const candidates=library.filter(item=>item.mode==='simulation');
  for (const item of candidates) choice.add(new Option(item.name,item.id));
  choice.value='rc-high-pass';
  let listenB=false;
  function referenceCircuit() {
    const item=candidates.find(item=>item.id===choice.value);
    return isolated(item.netlist,()=>{
      if (diodeNetwork()) fs=96000;
      build();
      return {C,N,M,Ainv,port:Ainv.port,rate:fs,probe:NI.out};
    });
  }
  function listen(useB) {
    listenB=useB;
    if (+$('#wet').value===0) $('#wet').value=100;
    if (mode.value==='riff' && $('#part').value==='drums') $('#drum-route').value='send';
    toggleBypass(false);
    labels();
  }
  $('#hear-a').onclick=()=>listen(false);
  $('#hear-b').onclick=()=>listen(true);
  $('#choose-a').onclick=()=>$('#pre').click();
  choice.onchange=()=>{
    try {
      active?.post?.({reference:referenceCircuit()});
      listen(true);
    } catch (error) {stop();message.textContent=error.message;}
  };
  function toggleBypass(value) {
    bypass=value;
    $('#music-bypass').setAttribute('aria-pressed',String(value));
    $('#music-bypass').textContent=value?'Hear circuit':'Hear original';
    update();
    sendControls();
  }
  $('#music-bypass').onclick=()=>toggleBypass(!bypass);
  function presetKey() {return 'c2dsp.mix.v1.'+$('#bank').value;}
  $('#store-preset').onclick=()=>{
    try {
      localStorage.setItem(presetKey(),JSON.stringify(ids.map(id=>field(id).value)));
      message.textContent='Mix saved on this device.';
    } catch {message.textContent='Local preset storage unavailable.';}
  };
  $('#recall-preset').onclick=()=>{
    try {
      const saved=JSON.parse(localStorage.getItem(presetKey()));
      if (!Array.isArray(saved) || saved.length!==ids.length) throw Error();
      const valid=ids.every((id,i)=>{
        const test=field(id).cloneNode(true);
        test.value=saved[i];
        return test.value!=='' && test.value===saved[i];
      });
      if (!valid) throw Error();
      if (active && +saved[ids.indexOf('channels')]!==active.channels) stop();
      ids.forEach((id,i)=>field(id).value=saved[i]);
      labels();
      toggleBypass(false);
      message.textContent='Mix recalled.';
    } catch {message.textContent='Save a valid mix in this slot first.';}
  };
  $('#channels').onchange=stop;
  function inputStatus() {
    message.textContent=active.monitoring?'Monitoring on.':'Monitoring off.';
  }
  monitorInput.onchange=()=>{
    if (active?.mode!=='line' || monitorInput.disabled) return;
    active.monitoring=monitorInput.checked;
    inputStatus();
    sendControls();
  };
  function controls(s) {
    return {listenB,values:liveSession?.values.slice(),probe:liveSession?.probe??probe,
      wet:bypass?0:+$('#wet').value/100,
      volume:s.mode==='line' && !s.monitoring?0:+$('#monitor').value/100,
      key:(s.note?.pitch??60)+bend, velocity:s.note?.velocity||0,loop:s.mode==='test'?$('#music-test-loop').checked:$('#music-loop').checked,
      gain:10**(+$('#drive').value/20),first:$('#fx1').value,second:$('#fx2').value,
      part:$('#part').value,tempo:+$('#tempo').value,drums:$('#drums').value,
      drumLevel:+$('#kit').value/100,route:$('#drum-route').value};
  }
  function prepareCircuit(s) {
    if (liveSession) {
      const {mode,amplitude}=liveSession;
      if (mode==='player') throw Error('This oscillator has no audio input. Choose a filter or Monotron.');
      return {mode,amplitude,rate:['drive','logic'].includes(mode)?96000:rate};
    }
    if (!circuitReady || dirty || N>32) throw Error('Load a valid circuit with at most 32 nodes.');
    s.parts=C;
    s.values=C.map(c=>c.v);
    const net=currentNetlist();
    return isolated(net,()=>{
      // Rebuild companion coefficients at the actual oversampled rate.
      if (diodeNetwork()) fs=96000;
      build();
      return {C,N,M,Ainv,port:Ainv.port,rate:fs};
    });
  }
  // Preserve the sequencer, file position and recording across library changes.
  let switching=null;
  function stopForChange() {
    if (!switching || active!==switching) stop();
  }
  async function changeCircuit(item,loadEntry) {
    const s=active;
    if (!s?.post || item.mode==='player' || s.mode==='line') {
      stop();
      return loadEntry(item);
    }
    const token=s.change=(s.change||0)+1;
    switching=s;
    try {
      await loadEntry(item);
      if (active!==s || token!==s.change) return;
      if ($('#current').textContent!==item.name) throw Error('Could not load '+item.name);
      listenB=false;
      s.post({config:prepareCircuit(s),controls:controls(s)});
      update();
    } catch(error) {
      if (active===s) {stop();message.textContent=error.message;}
    } finally {
      if (token===s.change) switching=null;
    }
  }
  function sendControls() {
    const s=active;
    if (!s?.post || switching===s) return;
    try {
      const config=!liveSession && !dirty && (s.parts!==C || C.some((p,i)=>p.v!==s.values[i]))?prepareCircuit(s):null;
      const next=controls(s), signature=JSON.stringify(next);
      if (config || signature!==s.last) {
        s.post({config,controls:next});
        s.last=signature;
      }
    } catch (error) {stop();message.textContent=error.message;}
  }
  function animate(s) {
    if (active!==s) return;
    sendControls();
    if (s.changed) {
      if (!s.frozen) draw(s);
      beats.forEach((node,i)=>node.classList.toggle('beat',i===s.beat));
      s.changed=false;
    }
    requestAnimationFrame(()=>animate(s));
  }
  function receive(s,data) {
    if (s!==active) return;
    if (data.error || data.done) {
      stop();
      if (data.error) message.textContent=data.error;
      return;
    }
    const {pcm}=data;
    if (data.scope) {
      s.scope=data.scope;
      s.cursor=data.cursor;
      s.changed=true;
    }
    s.beat=data.beat;
    if (recording && data.record===serial) {
      const count=Math.min(pcm.length,take.length-length);
      take.set(pcm.subarray(0,count),length);
      length+=count;
      if (length===take.length) endTake();
    }
  }
  async function connect(s) {
    const config=prepareCircuit(s);
    const options={config,reference:referenceCircuit(),mode:s.mode,channels:s.channels,controls:controls(s),samples:s.samples};
    if (context.audioWorklet && location.protocol!=='file:') {
      moduleReady??=context.audioWorklet.addModule(mount+'/music-worklet.js?v=0.10.1').catch(error=>{
        moduleReady=null;
        throw error;
      });
      await moduleReady;
      if (active!==s) return;
      const node=new AudioWorkletNode(context,'circuit-performance',{
        processorOptions:options,numberOfInputs:s.input?1:0,numberOfOutputs:1,outputChannelCount:[s.channels]});
      node.port.onmessage=event=>receive(s,event.data);
      node.onprocessorerror=()=>receive(s,{error:'Audio processor stopped.'});
      s.proc=node;
      s.post=data=>node.port.postMessage(data);
      panel.dataset.engine='worklet';
    } else {
      const engine=new PerformanceEngine(options);
      let rec=0;
      s.post=data=>{
        if (data.reference) engine.setReference(data.reference);
        if (data.config) engine.configure(data.config);
        if (data.controls) engine.controls=data.controls;
        if (data.record!==undefined) rec=data.record;
      };
      const pcm=new Float32Array(1024*s.channels);
      s.proc=context.createScriptProcessor(1024,s.input?s.channels:0,s.channels);
      s.proc.onaudioprocess=e=>{
        const channels=buffer=>Array.from({length:buffer.numberOfChannels},(_,i)=>buffer.getChannelData(i));
        try {
          // Chromium can supply a null buffer for a source with zero input channels.
          const input=e.inputBuffer?channels(e.inputBuffer):[];
          engine.render(input,channels(e.outputBuffer),pcm);
          receive(s,{pcm,scope:engine.scope,cursor:engine.cursor,record:rec,done:engine.done,beat:(engine.groove.tick>>2)%4});
        } catch(error) {receive(s,{error:error.message});}
      };
      panel.dataset.engine='fallback';
    }
    animate(s);
  }
  const traces=[
    ['music-trace-a','peak-a',1,'#39e783'],
    ['music-trace-b','peak-b',2,'#c4adff'],
    ['music-trace','peak-out',3,'#ffc367']
  ].map(([id,meter,index,color])=>({g:field(id).getContext('2d'),meter:field(meter),index,color}));
  const freeze=$('#freeze-traces'), fit=$('#fit-traces'), scale=$('#trace-scale');
  // Keep the displayed samples separate from the worklet and fallback rings.
  const shown={scope:new Float32Array(480*4),cursor:0};
  fit.onclick=()=>{
    fit.setAttribute('aria-pressed',String(fit.getAttribute('aria-pressed')!=='true'));
    paint();
  };
  function freezeTraces(value) {
    if (active) active.frozen=value;
    freeze.setAttribute('aria-pressed',String(value));
    freeze.textContent=value?'Resume traces':'Freeze traces';
  }
  freeze.onclick=()=>freezeTraces(!active.frozen);
  function draw(s) {
    freeze.disabled=fit.disabled=false;
    shown.scope.set(s.scope);
    shown.cursor=s.cursor;
    paint();
  }
  function paint() {
    const s=shown;
    let gain=1;
    if (fit.getAttribute('aria-pressed')==='true') {
      let peak=0;
      for (let i=0;i<s.scope.length;i++) peak=Math.max(peak,Math.abs(s.scope[i]));
      while (peak>0 && peak*gain<=0.5 && gain<64) gain*=2;
    }
    const label=gain+'×';
    if (scale.textContent!==label) scale.textContent=label;
    for (const {g,meter,index,color} of traces) {
      const {width,height}=g.canvas;
      g.clearRect(0,0,width,height);
      function trace(channel,stroke,weight) {
        g.strokeStyle=stroke;
        g.lineWidth=weight;
        g.beginPath();
        let peak=0;
        for (let i=0;i<480;i++) {
          const sample=s.scope[4*((s.cursor+i)%480)+channel];
          g.lineTo(i*width/480,height/2-(height/2-2)*sample*gain);
          peak=Math.max(peak,Math.abs(sample));
        }
        g.stroke();
        return peak;
      }
      if (index!==3) trace(0,'#849b90',1.5);
      const peak=trace(index,color,2);
      const db=Math.round(200*Math.log10(peak))/10;
      const reading=(peak?db.toFixed(1):'−∞')+' dBFS';
      if (meter.textContent!==reading) meter.textContent=reading;
    }
  }
  function endTake() {
    active?.post?.({record:0});
    recording=false;
    record.textContent='Record';
    record.setAttribute('aria-pressed','false');
    save.disabled=!length;
    if (length) save.textContent='Save take · '+(length/takeChannels/rate).toFixed(1)+' s WAV';
  }
  function stop() {
    ++version;
    const s=active;
    active=null;
    $('#mic-live').hidden=true;
    monitorInput.checked=false;
    monitorInput.disabled=true;
    panic();
    if (s?.proc) {
      s.post({stop:true});
      if (s.proc.port) {s.proc.port.onmessage=null;s.proc.port.close();}
      else s.proc.onaudioprocess=null;
      s.proc.disconnect();
    }
    beats.forEach(node=>node.classList.remove('beat'));
    freezeTraces(false);
    freeze.disabled=fit.disabled=true;
    fit.setAttribute('aria-pressed','false');
    scale.textContent='1×';
    shown.scope.fill(0);
    for (const {g,meter} of traces) {
      g.clearRect(0,0,g.canvas.width,g.canvas.height);
      meter.textContent='−∞ dBFS';
    }
    s?.input?.disconnect();
    s?.stream?.getTracks().forEach(track=>{track.onended=null;track.stop();});
    if (recording) endTake();
    if (s) message.textContent='Stopped.';
    stopButton.disabled=record.disabled=true;
    startButton.disabled=false;
  }
  record.onclick=()=>{
    if (recording) return endTake();
    takeChannels=active.channels;
    take=new Float32Array(limit*takeChannels);
    active.post({record:++serial});
    length=0;
    recording=true;
    save.disabled=true;
    record.textContent='End take';
    record.setAttribute('aria-pressed','true');
  };
  save.onclick=async()=>{
    const outputRate=+$('#wav-rate').value, channels=takeChannels;
    let pcm=take.subarray(0,length);
    try {
      if (outputRate!==rate) {
        const frames=pcm.length/channels;
        const ctx=new OfflineAudioContext(channels,Math.round(frames*outputRate/rate),outputRate);
        const source=ctx.createBufferSource();
        source.buffer=ctx.createBuffer(channels,frames,rate);
        for (let i=0;i<channels;i++) {
          const channel=source.buffer.getChannelData(i);
          for (let j=0;j<frames;j++) channel[j]=pcm[j*channels+i];
        }
        source.connect(ctx.destination);
        source.start();
        const buffer=await ctx.startRendering();
        pcm=new Float32Array(buffer.length*channels);
        for (let i=0;i<channels;i++) {
          const channel=buffer.getChannelData(i);
          for (let j=0;j<channel.length;j++) pcm[j*channels+i]=channel[j];
        }
      }
      downloadBlob(pcmWav(pcm,channels,outputRate),'circuit2dsp-take.wav');
    } catch(error) {message.textContent=error.message;}
  };
  async function decode(file,ctx) {
    if (!file || file.size>24*1024*1024) throw Error('Choose a local audio file up to 24 MB.');
    const buffer=await ctx.decodeAudioData(await file.arrayBuffer());
    if (!buffer.length || buffer.duration>180 || buffer.numberOfChannels>2)
      throw Error('Use a mono or stereo recording up to 3 minutes.');
    return Array.from({length:buffer.numberOfChannels},(_,i)=>buffer.getChannelData(i));
  }
  startButton.onclick=async()=>{
    pauseGeneratedSynth();
    stopProbeListening();
    stopLive();stopComparison();referenceAudio.pause();stop();
    const s=active={mode:mode.value,channels:+$('#channels').value,cursor:0,inputDevice:audioDevice.value};
    const token=version;
    startButton.disabled=true;
    stopButton.disabled=false;
    message.textContent='Preparing audio…';
    try {
      context??=new AudioContext({sampleRate:rate,latencyHint:'interactive'});
      await context.resume();
      if (version!==token) return;
      if (context.sampleRate!==rate) throw Error('This input requires a 48 kHz audio context.');
      if (liveSession?.mode==='player') throw Error('This oscillator has no audio input. Choose a filter or Monotron.');
      if (s.mode==='line') {
        if (!navigator.mediaDevices?.getUserMedia) throw Error('Audio input requires HTTPS or localhost.');
        message.textContent='Waiting for microphone permission…';
        const stream=await navigator.mediaDevices.getUserMedia(audioInputConstraints(s.channels,s.inputDevice));
        if (version!==token) {stream.getTracks().forEach(t=>t.stop());return;}
        s.stream=stream;
        void refreshAudioInputs();
        $('#mic-live').hidden=false;
        if (!stream.getAudioTracks().some(t=>t.readyState==='live')) throw Error('No active microphone. Check the input and try again.');
        s.input=context.createMediaStreamSource(stream);
        for (const track of stream.getTracks()) track.onended=()=>{
          if (active!==s) return;
          stop();
          message.textContent='Microphone disconnected.';
        };
      }
      if (s.mode==='file') s.samples=await decode(localFile,context);
      if (s.mode==='test') s.samples=[testInputSamples($('#music-test-signal').value,rate)];
      if (version!==token) return;
      await connect(s);
      if (version!==token) return;
      s.input?.connect(s.proc);
      s.proc.connect(context.destination);
      record.disabled=false;
      if (s.mode==='line') {
        monitorInput.disabled=false;
        inputStatus();
      } else message.textContent=s.mode==='keys'?'Ready for notes.':'Playing.';
    } catch(error) {
      if (version!==token) return;
      stop();
      const inputErrors={
        NotAllowedError:'Microphone access denied. Check site permissions and try again.',
        NotFoundError:'No microphone found. Connect an input and try again.',
        NotReadableError:'Microphone unavailable. Check whether another app is using it.',
        OverconstrainedError:'Selected audio input is unavailable. Refresh inputs and choose another device or System default.'
      };
      message.textContent=(s.mode==='line' && inputErrors[error.name]) || error.message;
    }
  };
  stopButton.onclick=stop;
  function update() {
    const name=$('#current').textContent;
    const node=liveSession?.model.probes[liveSession.probe] || (circuitReady?nm(probe):'Choose a circuit');
    const dry=bypass || +$('#wet').value===0;
    const parallel=mode.value==='riff' && $('#part').value==='drums' && $('#drum-route').value==='parallel';
    $('#choose-a').textContent=name+' · '+node+' ▾';
    $('#hear-a').setAttribute('aria-pressed',String(!listenB && !dry && !parallel));
    $('#hear-b').setAttribute('aria-pressed',String(listenB && !dry && !parallel));
    const route=listenB?'B · '+choice.selectedOptions[0].text+' · OUT':'A · '+name+' · '+node;
    $('#music-route').textContent=parallel?'Drums bypass both circuits':dry?'Original input':route+' · '+$('#wet').value+'% wet';
    let tip=tips[mode.value];
    if (mode.value==='riff') {
      const part=$('#part').value;
      const muted=$('#drums').value==='off' || +$('#kit').value===0;
      const route=$('#drum-route').value==='parallel'?'Drums bypass the circuit.':'Drums go through the circuit.';
      if (part==='bass') tip='Bass only. Plucks and drums are muted.';
      else if (part==='drums') tip=muted?'Raise the drum level to hear the kit.':'Drums only. '+route;
      else tip=muted?'Bass and plucks. Drums are muted.':'Bass and plucks. '+route;
    }
    const description=tip+(liveSession?.mode==='instrument'?
      (['line','file','test'].includes(mode.value)?' Monotron uses line input with the ribbon off.':' Notes play the Monotron ribbon.'):'');
    if ($('#music-tip').textContent!==description) $('#music-tip').textContent=description;
  }
  function open() {
    if (!panel.dataset.initialized) {
      if ($('#current').textContent===choice.selectedOptions[0].text) choice.value='rc-low-pass';
      panel.dataset.initialized='true';
    }
    panel.hidden=false;
    $('#perform').setAttribute('aria-expanded','true');
    labels();
    mode.focus();
    if (mode.value==='line') void refreshAudioInputs();
  }
  function close() {
    stop();disconnect();
    devicePicker.invalidate();
    panel.hidden=true;
    $('#perform').setAttribute('aria-expanded','false');
    $('#perform').focus();
  }
  mode.onchange=()=>{
    stop();disconnect();
    devicePicker.invalidate();
    if (mode.value==='line') void refreshAudioInputs();
    startButton.textContent=mode.value==='line'?'Enable mic':'Start';
    $('#music-line-row').hidden=mode.value!=='line';
    message.textContent='Ready';
    for (const selector of ['#groove-row','#part-label','#tempo-label','.beat-meter'])
      $(selector).hidden=mode.value!=='riff';
    $('#music-file-row').hidden=mode.value!=='file';
    $('#music-test-row').hidden=mode.value!=='test';
    $('#music-key-row').hidden=mode.value!=='keys';
    update();
  };
  function accept(file) {
    if (!file.type?.startsWith('audio/') && !/\.(wav|mp3|flac|m4a|ogg|aac|opus)$/i.test(file.name)) return false;
    open();mode.value='file';mode.onchange();localFile=file;
    message.textContent=file.name;
    return true;
  }
  $('#music-test-signal').onchange=()=>{stop();message.textContent='Test signal selected. Press Start.';};
  $('#music-test-loop').onchange=sendControls;
  $('#music-file').onchange=e=>{
    stop();
    localFile=e.target.files[0];
    message.textContent=localFile?.name||'';
  };
  for (const id of ids) field(id).oninput=()=>{labels();sendControls();};
  function openLine() {open();mode.value='line';mode.onchange();audioDevice.focus();}
  $('#probe-mic-aux').onclick=openLine;
  $('#live-mic-aux').onclick=openLine;
  $('#perform').onclick=()=>panel.hidden?open():close();
  $('#music-close').onclick=close;
  const observer=new MutationObserver(()=>{if (!panel.hidden) update();});
  for (const id of ['current','pn']) observer.observe($('#'+id),{childList:true});
  $('#osc-output').addEventListener('change',()=>queueMicrotask(update));
  window.addEventListener('pagehide',()=>{stop();disconnect();});
  document.addEventListener('visibilitychange',()=>{if (document.hidden) stop();});
  return {open,stop,accept,changeCircuit,stopForChange};
})();

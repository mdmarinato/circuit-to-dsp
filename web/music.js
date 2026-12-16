// Two 15-tap half-band FIRs, implemented as their even and odd phases.
// The combined group delay is seven input samples, also applied to the dry path.
function oversample2x(process) {
  const a=new Float64Array(8), b=new Float64Array(8), c=new Float64Array(8);
  function half(x,i) {
    return .30609409*(x[(i+3)&7]+x[(i+4)&7])-.068669*(x[(i+2)&7]+x[(i+5)&7])
      +.01624009*(x[(i+1)&7]+x[(i+6)&7])-.00366518*(x[i]+x[(i+7)&7]);
  }
  let i=0;
  return {
    dry:0,
    sample(u) {
      i=(i+7)&7;
      a[i]=u;
      this.dry=a[(i+7)&7];
      b[i]=process(2*half(a,i));
      c[i]=process(a[(i+3)&7]);
      return half(b,i)+.5*c[(i+4)&7];
    }
  };
}

// Local performance audio stays separate from voltage measurements and validation.
window.music = (() => {
  const panel=$('#music'), mode=$('#music-mode'), message=$('#music-status'), midiStatus=$('#midi-status');
  const startButton=$('#music-start'), stopButton=$('#music-stop'), record=$('#music-record');
  const save=$('#music-save'), device=$('#midi-device'), rate=48000, limit=120*rate;
  let context, active, version=0, localFile, take, recording=false, length=0;
  let midi, port, bend=0;
  const held=new Map(), buttons=new Map();
  const sequence=[36,36,43,48,39,39,46,43,34,34,41,46,43,39,38,31];
  const tips={
    riff:'A repeating bass line. Change the circuit controls while it plays.',
    file:'Choose or drop a browser-readable audio file up to 24 MB and 3 minutes. Stereo is mixed to mono.',
    line:'Use headphones to avoid feedback. Start requests microphone permission. Stop releases the input.',
    keys:'Press Start, then play the keys below or use A W S E D F T G Y H U J K. MIDI uses the last held note.'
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
  }
  function panic() {
    notesOff();
    if (active) active.note=null;
  }
  function midiMessage({data}) {
    const [status,key,value]=data, command=status&240;
    if (active?.mode!=='keys' || data.length!==3) return;
    if (command===144 || command===128)
      note((status&15)+'/'+key,key,command===144?value/127:0);
    if (command===224) bend=2*((key+128*value)-8192)/8192;
    if (command===176 && (key===123 || key===120)) panic();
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
    if (midi) midi.onstatechange=null;
    if (port) port.onmidimessage=null;
    midi=port=null;
    device.hidden=true;
    midiStatus.textContent='';
    $('#music-midi').textContent='Connect MIDI';
    panic();
  }
  $('#music-midi').onclick=async()=>{
    if (midi) return disconnect();
    try {
      if (!navigator.requestMIDIAccess) throw Error('Web MIDI requires a compatible browser with HTTPS or localhost.');
      const access=await navigator.requestMIDIAccess({sysex:false});
      if (panel.hidden || mode.value!=='keys') return;
      midi=access;
      midi.onstatechange=devices;
      devices();
      $('#music-midi').textContent='Disconnect MIDI';
    } catch (error) { midiStatus.textContent=error.message; }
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
  for (const event of ['keydown','keyup']) window.addEventListener(event,e=>{
    if (active?.mode!=='keys' || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
    if (event==='keydown' && e.target.matches('input,textarea,select,[contenteditable]')) return;
    const i=keys.indexOf(e.key.toLowerCase());
    if (i>=0) note('k'+i,60+i,event==='keydown'?1:0);
  });
  window.addEventListener('blur',panic);

  // Save the solver once per block. Don't run calibration or scope bookkeeping on music.
  function solverState() { return [C,nodes,NI,N,M,Ainv,probe,x,fs,R_]; }
  function restore(state) { [C,nodes,NI,N,M,Ainv,probe,x,fs,R_]=state; }
  function prepareCircuit(s) {
    if (liveSession) {
      if (liveSession.mode==='player') throw Error('The relaxation oscillator has no audio input. Choose a filter or Monotron.');
      s.model=liveSession.model;
      s.state=s.model.init();
      s.values=liveSession.values.slice();
      const session=liveSession;
      if (session.mode==='drive') {
        s.oversampled=oversample2x(u=>monitorVoltage(session,
          s.model.sample(s.state,u*session.amplitude,s.values,session.probe,96000)));
      }
      return;
    }
    if (!circuitReady || dirty || N>32) throw Error('Load a valid circuit with at most 32 nodes.');
    const net=currentNetlist(), target=nm(probe).toLowerCase();
    s.parts=C;
    s.values=C.map(c=>c.v);
    s.oversampled=diodeNetwork() && !dynamicPort()?oversample2x(step):null;
    s.circuit=isolated(net,()=>{
      probe=NI[target];
      if (!probe) throw Error('Select a connected listening probe.');
      build();
      return solverState();
    });
  }
  function playBlock(s,input,out) {
    const session=liveSession, keysMode=s.mode==='keys', riff=s.mode==='riff';
    const instrument=session?.mode==='instrument', line=!keysMode&&!riff;
    const wet=$('#wet').valueAsNumber/100, volume=$('#monitor').valueAsNumber/100;
    const loop=$('#music-loop').checked;
    if (session) {
      for (let i=0;i<s.values.length;i++) s.values[i]=session.values[i];
      if (instrument) {
        s.values[1]=0;
        s.values[9]=line?100:0;
      }
    } else {
      if (dirty) return;
      if (s.parts!==C || C.some((part,i)=>part.v!==s.values[i])) prepareCircuit(s);
      s.circuit[6]=probe;
    }
    const saved=solverState();
    if (!session) restore(s.circuit);
    try {
      const pitch=s.note?.pitch??60, velocity=s.note?.velocity??0;
      const hz=440*2**((pitch+bend-69)/12);
      for (let i=0;i<out.length;++i) {
        let u=0;
        if (s.mode==='file') {
          if (s.position>=s.samples.length && loop) s.position=0;
          if (s.position>=s.samples.length+rate) { s.done=true; break; }
          u=s.samples[s.position++]||0;
        } else if (s.mode==='line') u=input[i];
        else {
          const frame=s.position%7200;
          if (riff && frame===0)
            s.frequency=440*2**((sequence[Math.floor(s.position/7200)%sequence.length]-69)/12);
          if (keysMode && velocity) s.frequency=Math.min(1760,Math.max(30,hz));
          const amplitude=riff?(frame<5300 ? .8 : 0):velocity;
          s.env+=(amplitude-s.env)*(amplitude>s.env ? .012 : .003);
          const dt=s.frequency/rate;
          u=studioTone('saw',s.phase,dt)*s.env;
          s.phase=(s.phase+dt)%1;
          if (instrument) {
            s.values[0]=s.frequency;
            s.values[1]=s.env;
          }
          s.position++;
        }
        let y;
        if (s.oversampled) {
          y=s.oversampled.sample(u);
          u=s.oversampled.dry;
        } else if (session) {
          const volts=s.model.sample(s.state,u*session.amplitude,s.values,session.probe);
          y=monitorVoltage(session,volts);
        } else y=step(u);
        if (!Number.isFinite(y)) throw Error('Playback stopped because the circuit became unstable.');
        s.wet+=(wet-s.wet)*.004;
        s.level+=(volume-s.level)*.004;
        const mixed=Math.max(-1,Math.min(1,u+(y-u)*s.wet));
        s.trace[i]=mixed;
        out[i]=mixed*s.level;
        if (recording && length<limit) take[length++]=mixed;
      }
    } finally {
      if (!session) {
        s.circuit[9]=R_;
        restore(saved);
      }
    }
  }
  function draw(s) {
    const canvas=$('#music-trace'), g=canvas.getContext('2d');
    g.clearRect(0,0,480,76);
    g.strokeStyle='#294054';
    g.beginPath();g.moveTo(0,38);g.lineTo(480,38);g.stroke();
    g.strokeStyle='#53dfc5';
    g.beginPath();
    for (let i=0;i<480;i++) g.lineTo(i,38-36*s.trace[i]);
    g.stroke();
  }
  function endTake() {
    recording=false;
    record.textContent='Record';
    record.setAttribute('aria-pressed','false');
    save.disabled=!length;
    if (length) save.textContent='Save take · '+(length/rate).toFixed(1)+' s WAV';
  }
  function stop() {
    ++version;
    const s=active;
    active=null;
    panic();
    if (s?.proc) {s.proc.onaudioprocess=null;s.proc.disconnect();}
    s?.input?.disconnect();
    s?.stream?.getTracks().forEach(track=>track.stop());
    if (recording) endTake();
    if (s) message.textContent='Stopped.';
    stopButton.disabled=record.disabled=true;
    startButton.disabled=false;
  }
  record.onclick=()=>{
    if (recording) return endTake();
    take=new Float32Array(limit);
    length=0;
    recording=true;
    save.disabled=true;
    record.textContent='End take';
    record.setAttribute('aria-pressed','true');
  };
  save.onclick=()=>downloadBlob(monoWav(take.subarray(0,length)),'circuit2dsp-take.wav');
  async function decode(file,ctx) {
    if (!file || file.size>24*1024*1024) throw Error('Choose a local audio file up to 24 MB.');
    const buffer=await ctx.decodeAudioData(await file.arrayBuffer());
    if (!buffer.length || buffer.duration>180 || buffer.numberOfChannels>2)
      throw Error('Use a mono or stereo recording up to 3 minutes.');
    const mono=buffer.getChannelData(0);
    if (buffer.numberOfChannels===2) {
      const right=buffer.getChannelData(1);
      for (let i=0;i<mono.length;i++) mono[i]=(mono[i]+right[i])*.5;
    }
    return mono;
  }
  startButton.onclick=async()=>{
    if (playing) $('#play').click();
    stopLive();stopComparison();referenceAudio.pause();stop();
    const s=active={mode:mode.value,frequency:220,env:0,phase:0,position:0,level:0,
      wet:$('#wet').valueAsNumber/100,trace:new Float32Array(1024)};
    const token=version;
    startButton.disabled=true;
    stopButton.disabled=false;
    message.textContent='Preparing audio…';
    try {
      prepareCircuit(s);
      context??=new AudioContext({sampleRate:rate});
      await context.resume();
      if (version!==token) return;
      if (context.sampleRate!==rate) throw Error('This input requires a 48 kHz audio context.');
      if (s.mode==='line') {
        if (!navigator.mediaDevices?.getUserMedia) throw Error('Audio input requires HTTPS or localhost.');
        const stream=await navigator.mediaDevices.getUserMedia({audio:{
          echoCancellation:false,autoGainControl:false,noiseSuppression:false,channelCount:1
        }});
        if (version!==token) {stream.getTracks().forEach(t=>t.stop());return;}
        s.stream=stream;
        s.input=context.createMediaStreamSource(stream);
        for (const track of stream.getTracks()) track.onended=()=>{if (active===s) stop();};
      }
      if (s.mode==='file') s.samples=await decode(localFile,context);
      if (version!==token) return;
      s.proc=context.createScriptProcessor(1024,s.input?1:0,1);
      s.proc.onaudioprocess=e=>{
        if (s!==active) return;
        const out=e.outputBuffer.getChannelData(0);
        try {
          playBlock(s,s.input?e.inputBuffer.getChannelData(0):null,out);
          if (recording && length===limit) endTake();
          draw(s);
          if (s.done) stop();
        } catch (error) {out.fill(0);stop();message.textContent=error.message;}
      };
      s.input?.connect(s.proc);
      s.proc.connect(context.destination);
      record.disabled=false;
      message.textContent=s.mode==='keys'?'Ready for notes.':s.mode==='line'?'Microphone active.':'Playing.';
    } catch(error) {
      if (version===token) {stop();message.textContent=error.message;}
    }
  };
  stopButton.onclick=stop;
  function update() {
    $('#music-route').textContent=$('#current').textContent+' · '+(liveSession?.model.probes[liveSession.probe] || (circuitReady?nm(probe):'Choose a circuit'));
    $('#music-tip').textContent=tips[mode.value]+(liveSession?.mode==='instrument'?
      (['line','file'].includes(mode.value)?' Monotron uses line input with the ribbon off.':' Notes play the Monotron ribbon.'):'');
  }
  function open() {
    panel.hidden=false;
    $('#perform').setAttribute('aria-expanded','true');
    update();
    mode.focus();
  }
  function close() {
    stop();disconnect();
    panel.hidden=true;
    $('#perform').setAttribute('aria-expanded','false');
    $('#perform').focus();
  }
  mode.onchange=()=>{
    stop();disconnect();
    $('#music-file-row').hidden=mode.value!=='file';
    $('#music-key-row').hidden=mode.value!=='keys';
    update();
  };
  function accept(file) {
    if (!file.type?.startsWith('audio/') && !/\.(wav|mp3|flac|m4a|ogg|aac|opus)$/i.test(file.name)) return false;
    open();mode.value='file';mode.onchange();localFile=file;
    message.textContent=file.name;
    return true;
  }
  $('#music-file').onchange=e=>{
    stop();
    localFile=e.target.files[0];
    message.textContent=localFile?.name||'';
  };
  for (const id of ['wet','monitor'])
    $('#'+id).oninput=e=>$('#'+id+'-value').textContent=e.target.value+'%';
  $('#perform').onclick=()=>panel.hidden?open():close();
  $('#music-close').onclick=close;
  const observer=new MutationObserver(()=>{if (!panel.hidden) update();});
  for (const id of ['current','pn']) observer.observe($('#'+id),{childList:true});
  $('#osc-output').addEventListener('change',()=>queueMicrotask(update));
  window.addEventListener('pagehide',()=>{stop();disconnect();});
  document.addEventListener('visibilitychange',()=>{if (document.hidden) stop();});
  return {open,stop,accept};
})();

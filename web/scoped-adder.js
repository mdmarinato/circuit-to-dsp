/* Fixed local numerical reference selector. Never starts audio or compiles. */
(() => {
  'use strict';
  const rails = [12, 15];
  const boundaries = [[470,5600,100000],[4700,220000,82000],[47000,47000,6800]];
  const allowed = new Map(rails.flatMap(rail => boundaries.map(b =>
    ['adder-'+rail+'-'+b.join('-'),{rail,b}])));
  function profiles(payload) {
    if (!Array.isArray(payload) || payload.length !== allowed.size) throw Error('Invalid reference inventory.');
    const seen=new Set(), result=[];
    for (const item of payload) {
      const expected=allowed.get(item?.id);
      if (!expected || seen.has(item.id) || item.rail_v!==expected.rail ||
          !Array.isArray(item.source_load_ohm) || item.source_load_ohm.length!==3 ||
          !item.source_load_ohm.every((v,i)=>v===expected.b[i]) ||
          item.inputs!==6 || item.outputs!==2 || item.all_jacks_plugged!==true ||
          item.base_rate_hz!==48000 || item.internal_rate_hz!==384000 || item.latency_samples!==64 ||
          item.status!=='scoped_reference' || item.source_completeness!=='partial' ||
          item.whole_circuit_DSP_qualified!==false || item.plugin_qualified!==false || item.physical_fidelity!=='not_run') {
        throw Error('Unexpected reference scope.');
      }
      const e=item.sustained_evidence;
      const bounded=(v,limit)=>typeof v==='number' && Number.isFinite(v) && v>=0 && v<=limit;
      if (!e || e.scope!=='actual_scoped_csv_runner_independent_synthetic_multitone_translated_signal_only' ||
          e.active_passed!==12 || e.active_total!==12 || e.idle_passed!==12 || e.idle_total!==12 ||
          !bounded(e.max_gain_error_db,.001) || !bounded(e.max_phase_error_deg,.05) ||
          !bounded(e.max_idle_v_per_unit,1e-8) || e.hardware!=='not_run' ||
          !/^[a-f0-9]{64}$/.test(e.receipt_sha256)) throw Error('Missing exact signal evidence.');
      seen.add(item.id);
      result.push({id:item.id,rail:expected.rail,b:expected.b.slice(),evidence:e});
    }
    return result;
  }
  function commands(item,offline=false) {
    const checked=allowed.get(item?.id);
    if (!checked || item.rail!==checked.rail || item.b?.join(',')!==checked.b.join(',')) throw Error('Unknown profile.');
    const args=' --rail '+checked.rail+' --boundary '+checked.b.join(' ');
    return {
      download:offline?'scoped-references/'+item.id+'-source.zip':'studio/scoped-profiles/'+item.id+'/source.zip',
      export:'python scripts/export_scoped_adder.py'+args+' --out build/adder-reference',
      run:'python scripts/run_scoped_adder.py'+args+' --rate 48000 --input build/input.csv --out build/adder-run'
    };
  }
  function testFrames() {
    // Deterministic coherent synthetic excitation, not a recording or a
    // musical work. Six independent inputs, 0.2 s at 48 kHz, ±0.025 V.
    const tones=[230,680,1090,1790,2770,4310], rows=[];
    for(let i=0;i<9600;i++) rows.push(tones.map(f=>Number((.025*Math.sin(2*Math.PI*f*i/48000)).toFixed(9))));
    return rows;
  }
  function testCsv(){return 'in1,in2,in3,in4,in5,in6\n'+testFrames().map(r=>r.map(v=>v.toFixed(9)).join(',')).join('\n')+'\n';}
  function parseInput(text,rate){
    if(rate!==48000)throw Error('Explicit 48000 Hz required.');
    if(typeof text!=='string'||!text.length||text.length>8*1024*1024||/[^\x00-\x7f]/.test(text))throw Error('Require bounded ASCII CSV.');
    const rows=text.split(/\r\n|\n|\r/);
    if(rows[rows.length-1]==='')rows.pop();
    if(rows.shift()!=='in1,in2,in3,in4,in5,in6'||!rows.length||rows.length>65536)throw Error('Require exact header and bounded frames.');
    const number=/^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?$/;
    return rows.map(row=>{
      const fields=row.split(',');
      if(fields.length!==6||fields.some(v=>!number.test(v)))throw Error('Require six plain numeric fields.');
      const values=fields.map(Number);
      if(values.some(v=>!Number.isFinite(v)||Math.abs(v)>.1))throw Error('Voltage outside ±0.1 V.');
      return values;
    });
  }
  function renderFrames(identifier,runtime,frames){
    if(!allowed.has(identifier)||typeof runtime?.render!=='function')throw Error('Fixed runtime unavailable.');
    const output=runtime.render(identifier,frames);
    if(!Array.isArray(output)||output.length!==frames.length)throw Error('Invalid output length.');
    const peak=[0,0],sumSquares=[0,0];
    for(const row of output){
      if(!Array.isArray(row)||row.length!==2||row.some(v=>typeof v!=='number'||!Number.isFinite(v)))throw Error('Invalid output frame.');
      row.forEach((v,i)=>{peak[i]=Math.max(peak[i],Math.abs(v));sumSquares[i]+=v*v;});
    }
    return {identifier,frames:output.length,latency:64,peak,rms:sumSquares.map(v=>Math.sqrt(v/output.length)),csv:'out1,out2\n'+output.map(r=>r.join(',')).join('\n')+'\n'};
  }
  function renderFixture(identifier,runtime){return renderFrames(identifier,runtime,testFrames());}
  if (typeof module!=='undefined' && module.exports) module.exports={profiles,commands,testCsv,renderFixture,parseInput,renderFrames};
  if (typeof window==='undefined') return;
  const byId=id=>document.getElementById(id);
  const selector=byId('scoped-profile'),state=byId('scoped-status'),link=byId('scoped-download');
  const exportCommand=byId('scoped-export-command'),runCommand=byId('scoped-run-command'),evidence=byId('scoped-evidence');
  const renderButton=byId('scoped-render'),outputButton=byId('scoped-output-csv'),renderStatus=byId('scoped-render-status');
  const file=byId('scoped-file'),rate=byId('scoped-rate'),renderFile=byId('scoped-render-file');
  let items=[],result=null,revision=0;
  function updateButtons(){
    const ready=!selector.disabled&&typeof window.scopedAdderRuntime?.render==='function';
    renderButton.disabled=!ready;renderFile.disabled=!ready||file.files?.length!==1||!rate.checked;
  }
  function clearRender(message){revision++;result=null;outputButton.disabled=true;renderStatus.textContent=message;}
  function downloadCsv(csv,name){
    const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
    const a=document.createElement('a');a.href=url;a.download=name;
    document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function disable(message) {
    selector.disabled=true;renderButton.disabled=true;renderFile.disabled=true;clearRender(message);
    selector.replaceChildren(new Option('No profile loaded',''));
    link.hidden=true;link.removeAttribute('href');state.textContent=message;
    exportCommand.textContent='';runCommand.textContent='';evidence.textContent='';
  }
  function update() {
    const item=items.find(v=>v.id===selector.value);
    if (!item) {disable('Reference unavailable.');return;}
    clearRender('Ready to run the selected fixed profile.');
    updateButtons();
    if(renderButton.disabled)renderStatus.textContent='Fixed local runtime unavailable.';
    const c=commands(item,window.location.protocol==='file:');
    link.href=c.download;link.hidden=false;
    exportCommand.textContent=c.export;runCommand.textContent=c.run;
    const e=item.evidence;
    evidence.textContent='Independent six-input synthetic benchmark: '+e.active_passed+'/'+e.active_total+
      ' active, '+e.idle_passed+'/'+e.idle_total+' idle pass. Maximum gain error '+e.max_gain_error_db.toExponential(3)+
      ' dB; phase '+e.max_phase_error_deg.toExponential(3)+'°; idle '+e.max_idle_v_per_unit.toExponential(3)+
      ' V/unit. Translated model only; hardware unmeasured.';
    state.textContent=(window.location.protocol==='file:'?'Offline source archive available. ':'Source archive available. ')+'No executable, capture or physical validation.';
  }
  selector.addEventListener('change',update);
  byId('scoped-test-csv').addEventListener('click',()=>downloadCsv(testCsv(),'adder-six-channel-test.csv'));
  function run(useFile){
    const item=items.find(v=>v.id===selector.value);
    if(!item||(useFile?renderFile.disabled:renderButton.disabled))return;
    clearRender('Running local numerical reference…');const runRevision=revision;
    renderButton.disabled=true;renderFile.disabled=true;
    const picked=useFile?file.files[0]:null;
    setTimeout(async()=>{
      if(runRevision!==revision)return;
      try{
        let frames=null;
        if(useFile){
          if(!picked||!picked.size||picked.size>8*1024*1024)throw Error('Invalid file size.');
          const bytes=new Uint8Array(await picked.arrayBuffer());
          if(runRevision!==revision)return;
          if(bytes.some(b=>b>127))throw Error('Non-ASCII input.');
          frames=parseInput(new TextDecoder().decode(bytes),48000);
        }
        if(runRevision!==revision)return;
        result=useFile?renderFrames(item.id,window.scopedAdderRuntime,frames):renderFixture(item.id,window.scopedAdderRuntime);
        renderStatus.textContent=result.frames+' samples per output; latency '+result.latency+' samples (retained). Peak V: '+result.peak.map(v=>v.toExponential(4)).join(' / ')+'; RMS V: '+result.rms.map(v=>v.toExponential(4)).join(' / ')+'. Numerical reference only.';
        outputButton.disabled=false;
      }catch(error){if(runRevision!==revision)return;clearRender('Local numerical reference refused: require the exact bounded six-channel CSV and fixed runtime. No output available.');}
      updateButtons();
    },0);
  }
  renderButton.addEventListener('click',()=>run(false));
  renderFile.addEventListener('click',()=>run(true));
  for(const input of [file,rate])input.addEventListener('change',()=>{clearRender('Input selection changed. Run again to obtain new output.');updateButtons();});
  outputButton.addEventListener('click',()=>{
    if(result&&result.identifier===selector.value)downloadCsv(result.csv,result.identifier+'-numerical-output.csv');
  });
  async function load() {
    disable('Reading fixed reference evidence…');
    try {
      if (window.location.protocol==='file:') {
        items=profiles(globalThis.scopedReferenceDownloads);
      } else if (['http:','https:'].includes(window.location.protocol)) {
        const response=await fetch('studio/scoped-profiles',{cache:'no-store',credentials:'same-origin'});
        if(!response.ok)throw Error('Reference evidence unavailable.');
        items=profiles(await response.json());
      } else throw Error('Unsupported reference origin.');
      selector.replaceChildren(...items.map(v=>new Option('±'+v.rail+' V · source '+v.b[0]+' Ω · loads '+v.b[1]+' / '+v.b[2]+' Ω',v.id)));
      selector.disabled=false;update();
    } catch(error) {disable('Reference unavailable. No substitute profile was selected.');}
  }
  void load();
})();

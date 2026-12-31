/* Read-only fixed signal references. No compiler, audio access or upload. */
(()=>{
  'use strict';
  const archiveHash='0f06435386b2880e1865f6bfdbf314234209fac83fa25893edef4beabd3346f4';
  const runnerHash='fe3151d2ea3903711e374569e46f818e8f56880ff555ee2577096d3d6efd5752';
  const allowed=new Map();
  for(const rail of [12,15])for(const j1 of [false,true])for(const j3 of [false,true])for(const j2 of [false,true])
    for(const fractions of [[.1,.9],[.5,.5],[.9,.1]]){
      const mask=[j1,j3,j2],id='attenuverter-'+rail+'-'+mask.map(Number).join('')+'-'+fractions.map(v=>Math.round(v*10)).join('-');
      let active=0;
      for(const driver of [0,1]){
        const u1=j1&&driver===0,u2=j3?driver===1:u1;
        active+=2*(Number(u1)+Number(u2||(u1&&!j2)));
      }
      allowed.set(id,{rail,mask,fractions,active});
    }
  const bounded=(v,limit)=>typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=limit;
  function validate(data){
    if(!data||data.archive_contains_executable!==false||data.source_archive_sha256!==archiveHash||data.source_archive_bytes!==48168||
       !Array.isArray(data.profiles)||data.profiles.length!==48)throw Error('Exact inventory unavailable.');
    const items=new Map();
    for(const v of data.profiles){
      const exp=allowed.get(v?.id),e=v?.sustained_evidence;
      if(!exp||items.has(v.id)||v.rail_v!==exp.rail||
         JSON.stringify(v.jack_mask_J1_J3_J2)!==JSON.stringify(exp.mask)||
         JSON.stringify(v.gain_resistance_fractions)!==JSON.stringify(exp.fractions)||
         JSON.stringify(v.external_output_load_ohm)!==JSON.stringify([exp.mask[2]?100000:null,100000])||
         v.inputs!==2||v.outputs!==2||v.base_rate_hz!==48000||v.internal_rate_hz!==384000||v.latency_samples!==64||
         v.mapping!=='minimax_20k_8x'||v.source_completeness!=='partial'||v.AC_deviation_only!==true||
         v.DC_offset_qualified!==false||v.whole_circuit_DSP_qualified!==false||v.actual_reference_qualified!==false||
         v.plugin_qualified!==false||v.physical_fidelity!=='not_run'||!e||e.receipt_sha256!==runnerHash||
         e.active_passed!==exp.active||e.active_total!==exp.active||e.idle_passed!==8-exp.active||e.idle_total!==8-exp.active||
         (exp.active===0?(e.max_gain_error_db!==null||e.max_phase_error_deg!==null):
            !(bounded(e.max_gain_error_db,.001)&&bounded(e.max_phase_error_deg,.05)))||
         (exp.active===8?e.max_idle_v_per_unit!==null:!bounded(e.max_idle_v_per_unit,1e-8)))throw Error('Unexpected fixed reference scope.');
      items.set(v.id,{...exp,id:v.id,evidence:e});
    }
    return items;
  }
  function validateRuntime(items,bank,receipt){
    if(!(items instanceof Map)||items.size!==48||!bank||bank.rate!==48000||bank.factor!==8||
       !bank.profiles||Object.keys(bank.profiles).length!==48||!receipt||
       receipt.scope!=='actual_static_js_attenuverter_independent_translated_signal_only'||
       receipt.receipt_sha256!=='b9bfcb59ea5da13a0a4bc038eb0deaca8aecfdd92660a2e226186995aaf9f601'||
       receipt.whole_circuit_DSP_qualified!==false||receipt.physical_fidelity!=='not_run'||
       !receipt.profiles||Object.keys(receipt.profiles).length!==48)throw Error('Exact local runtime evidence unavailable.');
    const result=new Map();
    for(const [id,item] of items){
      const kernel=bank.profiles[id],e=receipt.profiles[id];
      if(!kernel||typeof kernel.create!=='function'||!e||!/^[a-f0-9]{64}$/.test(e.source_sha256)||
         !/^[a-f0-9]{64}$/.test(e.js_sha256)||e.source_sha256!==kernel.sourceSha256||e.js_sha256!==kernel.jsSha256||
         e.active_total!==item.active||e.idle_total!==8-item.active||
         (item.active===0?(e.max_gain_error_db!==null||e.max_phase_error_deg!==null):
           !(bounded(e.max_gain_error_db,.001)&&bounded(e.max_phase_error_deg,.05)))||
         (item.active===8?e.max_idle_v_per_unit!==null:!bounded(e.max_idle_v_per_unit,1e-8)))throw Error('Exact local runtime identity or gate differs.');
      result.set(id,e);
    }
    return result;
  }
  function commands(id){
    const v=allowed.get(id);if(!v)throw Error('Unknown fixed choice.');
    const args=' --rail '+v.rail+' --jacks '+v.mask.map(Number).join(' ')+' --gain-fractions '+v.fractions.join(' ');
    return {export:'python scripts/export_scoped_attenuverter.py'+args+' --out build/attenuverter-reference',
            run:'python scripts/run_scoped_attenuverter.py'+args+' --rate 48000 --input build/input.csv --out build/attenuverter-run'};
  }
  if(typeof module!=='undefined'&&module.exports)module.exports={validate,validateRuntime,commands};
  if(typeof window==='undefined')return;
  const byId=id=>document.getElementById(id),ids=['atten-rail','atten-j1','atten-j3','atten-j2','atten-fractions'];
  const selectors=ids.map(byId),status=byId('atten-status'),evidence=byId('atten-evidence'),link=byId('atten-download');
  const fixtureButton=byId('atten-test-csv'),renderButton=byId('atten-render'),file=byId('atten-file'),rate=byId('atten-rate'),
    fileButton=byId('atten-file-render'),outputButton=byId('atten-output-csv'),runStatus=byId('atten-render-status'),jsEvidence=byId('atten-js-evidence');
  const csvUtil=window.scopedSignalCsv,runtime=window.scopedAttenuverterRuntime;
  let items,runtimeItems,result=null,selected=null,revision=0;
  function clearResult(message){revision++;result=null;outputButton.disabled=true;runStatus.textContent=message;}
  function updateButtons(){
    const ready=!!selected&&!!runtimeItems?.get(selected)&&typeof runtime?.render==='function'&&!!csvUtil;
    fixtureButton.disabled=!ready;renderButton.disabled=!ready;
    fileButton.disabled=!ready||file.files?.length!==1||!rate.checked;
  }
  function download(data,name){
    const url=URL.createObjectURL(new Blob([data],{type:'text/csv;charset=utf-8'}));
    const a=document.createElement('a');a.href=url;a.download=name;
    document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function run(fromFile){
    if(!selected||(fromFile?fileButton.disabled:renderButton.disabled))return;
    const id=selected,picked=fromFile?file.files[0]:null;
    clearResult('Running local numerical reference…');const generation=revision;
    renderButton.disabled=true;fileButton.disabled=true;
    setTimeout(async()=>{
      if(generation!==revision)return;
      try{
        let frames;
        if(fromFile){
          if(!picked||!picked.size||picked.size>csvUtil.maxBytes)throw Error('Invalid file size.');
          const bytes=new Uint8Array(await picked.arrayBuffer());
          if(generation!==revision)return;
          if(bytes.some(b=>b>127))throw Error('Non-ASCII input.');
          frames=csvUtil.parse(new TextDecoder().decode(bytes),2,48000);
        }else frames=csvUtil.fixture();
        if(generation!==revision)return;
        result=csvUtil.render(runtime,id,frames,2);
        runStatus.textContent=result.frames+' samples per output; latency '+result.latency+' samples retained. Peak V: '+result.peak.map(v=>v.toExponential(4)).join(' / ')+'; RMS V: '+result.rms.map(v=>v.toExponential(4)).join(' / ')+'. AC-deviation numerical reference only.';
        outputButton.disabled=false;
      }catch(error){if(generation!==revision)return;clearResult('Local numerical reference refused. No output available. Require exact bounded two-input CSV and fixed runtime.');}
      updateButtons();
    },0);
  }
  fixtureButton.addEventListener('click',()=>{if(!fixtureButton.disabled)download(csvUtil.csv(csvUtil.fixture(),2),'attenuverter-two-input-test.csv');});
  renderButton.addEventListener('click',()=>run(false));fileButton.addEventListener('click',()=>run(true));
  outputButton.addEventListener('click',()=>{if(result&&result.identifier===selected)download(result.csv,selected+'-numerical-output.csv');});
  for(const input of [file,rate])input.addEventListener('change',()=>{clearResult('Input selection changed. Run again to obtain new output.');updateButtons();});

  function disable(){
    selectors.forEach(v=>v.disabled=true);status.textContent='Fixed reference unavailable. No substitute was selected.';
    evidence.textContent='';jsEvidence.textContent='';selected=null;clearResult('Fixed runtime unavailable.');updateButtons();link.hidden=true;link.removeAttribute('href');
    byId('atten-export').textContent='';byId('atten-run').textContent='';
  }
  function update(){
    const [rail,j1,j3,j2,fractions]=selectors.map(v=>v.value);
    const id='attenuverter-'+rail+'-'+j1+j3+j2+'-'+fractions,item=items.get(id);
    if(!item){disable();return;}
    selected=id;clearResult('Ready to run the selected fixed numerical reference.');updateButtons();
    const j=runtimeItems?.get(id);
    jsEvidence.textContent=j?'Local JS benchmark: '+j.active_total+'/'+j.active_total+' active, '+j.idle_total+'/'+j.idle_total+' idle pass. '+(j.active_total?'Max active '+j.max_gain_error_db.toExponential(3)+' dB / '+j.max_phase_error_deg.toExponential(3)+'°. ':'Idle-only: no measured active gain or phase. ')+' Node numerical test, not live device.':'Exact numerical runtime unavailable. Source reference remains available.';
    if(renderButton.disabled)runStatus.textContent='Exact numerical runtime unavailable.';
    const e=item.evidence,c=commands(id);
    status.textContent=item.id+' · fixed AC-deviation signal reference';
    evidence.textContent=e.active_passed+'/'+e.active_total+' active, '+e.idle_passed+'/'+e.idle_total+' idle pass. '+
      (e.active_total?'Maximum active gain '+e.max_gain_error_db.toExponential(3)+' dB; phase '+e.max_phase_error_deg.toExponential(3)+'°. ':'Idle-only: no measured active gain or phase. ')+
      (e.idle_total?'Maximum idle '+e.max_idle_v_per_unit.toExponential(3)+' V/unit. ':'')+' Hardware unmeasured.';
    byId('atten-export').textContent=c.export;byId('atten-run').textContent=c.run;
    link.href='scoped-attenuverter-sources.zip';link.hidden=false;
  }
  try{
    items=validate(globalThis.scopedAttenuverterDownloads);
    try{runtimeItems=validateRuntime(items,globalThis.scopedAttenuverterKernelBank,globalThis.scopedAttenuverterRuntimeEvidence);}catch(error){runtimeItems=null;}
    selectors.forEach(v=>{v.disabled=false;v.addEventListener('change',update);});update();
  }catch(error){disable();}
})();

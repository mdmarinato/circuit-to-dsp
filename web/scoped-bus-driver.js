/* Read-only fixed signal reference selection. No compile, audio or upload. */
(()=>{
 'use strict';
 const archiveHash='239900d0ce0a3dd671d132d613ad12e99a59b922e889f724a7f1822e038de681';
 const runnerHash='09bba398d55e7e564e3ab5ef79348165acadbbadf224062d7f9b06061b7bc355';
 const ports=['cvfront','cvbusbuffer','gatefront','gatebusbuffer','buscv','busgate'];
 const allowed=new Map();
 for(const rail of [12,15])for(const cv of [false,true])for(const gate of [false,true])for(const closed of [false,true])for(const rs of [0,1000]){
   const mask=[cv,gate],id='bus-driver-'+rail+'-'+mask.map(Number).join('')+'-'+Number(closed)+'-'+rs;
   allowed.set(id,{rail,mask,closed,rs,active:2*(Number(cv)+Number(gate))*(2+Number(closed))});
 }
 const bounded=(v,limit)=>typeof v==='number'&&Number.isFinite(v)&&v>=0&&v<=limit;
 function validate(data){
   if(!data||data.archive_contains_executable!==false||data.source_archive_sha256!==archiveHash||data.source_archive_bytes!==37849||
      !Array.isArray(data.profiles)||data.profiles.length!==32)throw Error('Exact fixed inventory unavailable.');
   const items=new Map();
   for(const v of data.profiles){
     const a=allowed.get(v?.id),e=v?.sustained_evidence;
     if(!a||items.has(v.id)||v.rail_v!==a.rail||JSON.stringify(v.jack_patched_CV_gate)!==JSON.stringify(a.mask)||
        v.switch_closed!==a.closed||v.patched_input_source_ohm!==a.rs||v.inputs!==2||
        JSON.stringify(v.input_names)!==JSON.stringify(['cv','gate'])||JSON.stringify(v.output_observations)!==JSON.stringify(ports)||
        !v.bench_load_ohm||Object.keys(v.bench_load_ohm).length!==4||
        v.bench_load_ohm.cvfront!==10000||v.bench_load_ohm.buscv!==22000||v.bench_load_ohm.gatefront!==47000||v.bench_load_ohm.busgate!==100000||
        v.base_rate_hz!==48000||v.internal_rate_hz!==384000||v.latency_samples!==64||v.AC_deviation_only!==true||
        v.source_completeness!=='partial'||v.gate_threshold_qualified!==false||v.whole_circuit_DSP_qualified!==false||
        v.actual_power_qualified!==false||v.actual_vendor_model_qualified!==false||v.bus_interaction_qualified!==false||
        v.plugin_qualified!==false||v.physical_fidelity!=='not_run'||!e||e.receipt_sha256!==runnerHash||
        e.active_passed!==a.active||e.active_total!==a.active||e.idle_passed!==24-a.active||e.idle_total!==24-a.active||
        (a.active===0?(e.max_gain_error_db!==null||e.max_phase_error_deg!==null):
          !(bounded(e.max_gain_error_db,.001)&&bounded(e.max_phase_error_deg,.05)))||!bounded(e.max_idle_v_per_unit,1e-8))
          throw Error('Unexpected fixed reference scope.');
     items.set(v.id,{...a,id:v.id,evidence:e});
   }
   return items;
 }
 function validateRuntime(items,bank,receipt){
   if(!(items instanceof Map)||items.size!==32||!bank||bank.rate!==48000||bank.factor!==8||
      !bank.profiles||Object.keys(bank.profiles).length!==32||!receipt||
      receipt.scope!=='actual_static_js_bus_driver_independent_translated_signal_only'||
      receipt.receipt_sha256!=='a04bbf541aaa359676ca9c29a213ac73a229d36d87fdf22e01d6c8db2ce1bdda'||
      receipt.whole_circuit_DSP_qualified!==false||receipt.actual_power_qualified!==false||receipt.bus_interaction_qualified!==false||
      receipt.physical_fidelity!=='not_run'||!receipt.profiles||Object.keys(receipt.profiles).length!==32)
        throw Error('Exact local runtime evidence unavailable.');
   const out=new Map();
   for(const [id,item] of items){
     const k=bank.profiles[id],e=receipt.profiles[id];
     if(!k||typeof k.create!=='function'||!e||!/^[a-f0-9]{64}$/.test(e.source_sha256)||!/^[a-f0-9]{64}$/.test(e.js_sha256)||
        e.source_sha256!==k.sourceSha256||e.js_sha256!==k.jsSha256||e.active_total!==item.active||e.idle_total!==24-item.active||
        (item.active===0?(e.max_gain_error_db!==null||e.max_phase_error_deg!==null):
         !(bounded(e.max_gain_error_db,.001)&&bounded(e.max_phase_error_deg,.05)))||!bounded(e.max_idle_v_per_unit,1e-8))
       throw Error('Exact local runtime identity or gate differs.');
     out.set(id,e);
   }
   return out;
 }
 function commands(id){
   const v=allowed.get(id);if(!v)throw Error('Unknown fixed choice.');
   const args=' --rail '+v.rail+' --jacks '+v.mask.map(Number).join(' ')+' --switch '+Number(v.closed)+' --source-ohm '+v.rs;
   return {export:'python scripts/export_scoped_bus_driver.py'+args+' --out build/bus-driver-reference',
           run:'python scripts/run_scoped_bus_driver.py'+args+' --rate 48000 --input build/input.csv --out build/bus-driver-run'};
 }
 if(typeof module!=='undefined'&&module.exports)module.exports={validate,validateRuntime,commands};
 if(typeof window==='undefined')return;
 const byId=id=>document.getElementById(id),selectors=['bus-rail','bus-cv','bus-gate','bus-switch','bus-source'].map(byId);
 const status=byId('bus-status'),evidence=byId('bus-evidence'),link=byId('bus-download');
 const fixtureButton=byId('bus-test-csv'),renderButton=byId('bus-render'),file=byId('bus-file'),rate=byId('bus-rate'),
   fileButton=byId('bus-file-render'),outputButton=byId('bus-output-csv'),runStatus=byId('bus-render-status'),
   measurements=byId('bus-results'),jsEvidence=byId('bus-js-evidence');
 const csvUtil=window.scopedSignalCsv,runtime=window.scopedBusDriverRuntime;
 let items,runtimeItems,result=null,selected=null,revision=0;
 function clearResult(message){revision++;result=null;outputButton.disabled=true;runStatus.textContent=message;measurements.textContent='';}
 function updateButtons(){
   const ready=!!selected&&!!runtimeItems?.get(selected)&&typeof runtime?.render==='function'&&!!csvUtil;
   fixtureButton.disabled=!ready;renderButton.disabled=!ready;fileButton.disabled=!ready||file.files?.length!==1||!rate.checked;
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
       }else frames=csvUtil.fixture('bus-driver');
       if(generation!==revision)return;
       result=csvUtil.render(runtime,id,frames,2,ports);
       runStatus.textContent=result.frames+' samples per observation; latency '+result.latency+' samples retained. AC-deviation numerical reference only.';
       measurements.textContent=ports.map((v,i)=>v+': peak '+result.peak[i].toExponential(4)+' V, RMS '+result.rms[i].toExponential(4)+' V').join('\n');
       outputButton.disabled=false;
     }catch(error){if(generation!==revision)return;clearResult('Local numerical reference refused. No output available. Require exact bounded two-input CSV and fixed runtime.');}
     updateButtons();
   },0);
 }
 fixtureButton.addEventListener('click',()=>{if(!fixtureButton.disabled)download(csvUtil.csv(csvUtil.fixture('bus-driver'),2),'bus-driver-two-input-test.csv');});
 renderButton.addEventListener('click',()=>run(false));fileButton.addEventListener('click',()=>run(true));
 outputButton.addEventListener('click',()=>{if(result&&result.identifier===selected)download(result.csv,selected+'-numerical-output.csv');});
 for(const input of [file,rate])input.addEventListener('change',()=>{clearResult('Input selection changed. Run again to obtain new output.');updateButtons();});

 function disable(){
   selectors.forEach(v=>v.disabled=true);status.textContent='Fixed reference unavailable. No substitute was selected.';
   evidence.textContent='';jsEvidence.textContent='';selected=null;clearResult('Fixed runtime unavailable.');updateButtons();link.hidden=true;link.removeAttribute('href');byId('bus-export').textContent='';byId('bus-run').textContent='';
 }
 function update(){
   const [rail,cv,gate,closed,rs]=selectors.map(v=>v.value),id='bus-driver-'+rail+'-'+cv+gate+'-'+closed+'-'+rs,item=items.get(id);
   if(!item){disable();return;}
   selected=id;clearResult('Ready to run the selected fixed numerical reference.');updateButtons();
   const j=runtimeItems?.get(id);
   jsEvidence.textContent=j?'Local JS benchmark: '+j.active_total+'/'+j.active_total+' active, '+j.idle_total+'/'+j.idle_total+' idle pass. '+(j.active_total?'Max active '+j.max_gain_error_db.toExponential(3)+' dB / '+j.max_phase_error_deg.toExponential(3)+'°. ':'Idle-only: no measured active gain or phase. ')+' Power refused; Node numerical validation only.':'Exact numerical runtime unavailable. Source reference remains available.';
   if(renderButton.disabled)runStatus.textContent='Exact numerical runtime unavailable.';
   const e=item.evidence,c=commands(id);
   status.textContent=item.id+' · fixed AC-deviation reference';
   evidence.textContent=e.active_passed+'/'+e.active_total+' active, '+e.idle_passed+'/'+e.idle_total+' idle pass. '+
      (e.active_total?'Maximum active gain '+e.max_gain_error_db.toExponential(3)+' dB; phase '+e.max_phase_error_deg.toExponential(3)+'°. ':'Idle-only: no measured active gain or phase. ')+
      'Maximum idle '+e.max_idle_v_per_unit.toExponential(3)+' V/unit. Power refused; hardware unmeasured.';
   byId('bus-export').textContent=c.export;byId('bus-run').textContent=c.run;link.href='scoped-bus-driver-sources.zip';link.hidden=false;
 }
 try{items=validate(globalThis.scopedBusDriverDownloads);
   try{runtimeItems=validateRuntime(items,globalThis.scopedBusDriverKernelBank,globalThis.scopedBusDriverRuntimeEvidence);}catch(error){runtimeItems=null;}
   selectors.forEach(v=>{v.disabled=false;v.addEventListener('change',update);});update();}
 catch(error){disable();}
})();

/* Read-only source reference selector. Never starts audio or compiles. */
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
  function testCsv() {
    // Deterministic coherent synthetic excitation, not a recording or a
    // musical work. Six independent inputs, 0.2 s at 48 kHz, ±0.025 V.
    const tones=[230,680,1090,1790,2770,4310], rows=['in1,in2,in3,in4,in5,in6'];
    for(let i=0;i<9600;i++) rows.push(tones.map(f=>(.025*Math.sin(2*Math.PI*f*i/48000)).toFixed(9)).join(','));
    return rows.join('\n')+'\n';
  }
  if (typeof module!=='undefined' && module.exports) module.exports={profiles,commands,testCsv};
  if (typeof window==='undefined') return;
  const byId=id=>document.getElementById(id);
  const selector=byId('scoped-profile'),state=byId('scoped-status'),link=byId('scoped-download');
  const exportCommand=byId('scoped-export-command'),runCommand=byId('scoped-run-command'),evidence=byId('scoped-evidence');
  let items=[];
  function disable(message) {
    selector.disabled=true;
    selector.replaceChildren(new Option('No profile loaded',''));
    link.hidden=true;link.removeAttribute('href');state.textContent=message;
    exportCommand.textContent='';runCommand.textContent='';evidence.textContent='';
  }
  function update() {
    const item=items.find(v=>v.id===selector.value);
    if (!item) {disable('Reference unavailable.');return;}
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
  byId('scoped-test-csv').addEventListener('click',()=>{
    const url=URL.createObjectURL(new Blob([testCsv()],{type:'text/csv;charset=utf-8'}));
    const a=document.createElement('a');a.href=url;a.download='adder-six-channel-test.csv';
    document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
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

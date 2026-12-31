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
      seen.add(item.id);
      result.push({id:item.id,rail:expected.rail,b:expected.b.slice()});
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
  if (typeof module!=='undefined' && module.exports) module.exports={profiles,commands};
  if (typeof window==='undefined') return;
  const byId=id=>document.getElementById(id);
  const selector=byId('scoped-profile'),state=byId('scoped-status'),link=byId('scoped-download');
  const exportCommand=byId('scoped-export-command'),runCommand=byId('scoped-run-command');
  let items=[];
  function disable(message) {
    selector.disabled=true;
    selector.replaceChildren(new Option('No profile loaded',''));
    link.hidden=true;link.removeAttribute('href');state.textContent=message;
    exportCommand.textContent='';runCommand.textContent='';
  }
  function update() {
    const item=items.find(v=>v.id===selector.value);
    if (!item) {disable('Reference unavailable.');return;}
    const c=commands(item,window.location.protocol==='file:');
    link.href=c.download;link.hidden=false;
    exportCommand.textContent=c.export;runCommand.textContent=c.run;
    state.textContent=(window.location.protocol==='file:'?'Offline source archive available. ':'Source archive available. ')+'No executable, capture or physical validation.';
  }
  selector.addEventListener('change',update);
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

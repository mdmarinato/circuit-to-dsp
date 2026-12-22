// A correction is a new, explicit circuit. The original inspection remains immutable.
const drawingEditor=(()=>{
  const panel=$('#drawing-editor'), picker=$('#edit-part'), map=$('#inspection-map');
  const status=$('#edit-status'), confirm=$('#edit-confirm'), check=$('#edit-check');
  const roles={R:['A','B'],C:['A','B'],L:['A','B'],D:['anode','cathode'],O:['output','negative','positive']};
  const kinds={resistor:'R',capacitor:'C',inductor:'L',diode:'D',LED:'D','op-amp':'O'};
  let report, select, state, initial, current, pick, pending, verified;
  const undo=[];
  function invalidate() {
    pending?.abort();
    pending=verified=pick=null;
    for (const button of panel.querySelectorAll('[aria-pressed="true"]'))
      button.setAttribute('aria-pressed','false');
    confirm.disabled=confirm.checked=false;
    check.disabled=$('#edit-vult').disabled=true;
    status.textContent='';
  }
  function clear() {
    invalidate();
    panel.hidden=true;
    panel.open=false;
    report=state=initial=null;
    undo.length=0;
  }
  function change(fn,redraw=true) {
    undo.push(JSON.stringify({state,current}));
    if (undo.length>32) undo.shift();
    invalidate();
    fn();
    if (redraw) render();
  }
  function guess(names) {
    const nets=new Set(report.ports.filter(p=>names.includes(p.label)).map(p=>p.net));
    return nets.size===1?[...nets][0]||'':'';
  }
  function open(data,focus) {
    clear();
    report=data;
    select=focus;
    const hints=data.ac_anchor_hints||{};
    state={ports:[hints.input||guess(['IN']),hints.output||guess(['OUT']),hints.ground||guess(['GND','ground symbol'])],
      parts:data.components.map(part=>{
        const type=kinds[part.kind]||'?', pins=part.pins||[];
        const names=roles[type]||pins.map((pin,i)=>pin.role||String(i+1));
        const ordered=type==='D'||type==='O';
        const points=names.map((name,i)=>ordered?pins.find(pin=>pin.role===name):pins[i]);
        const label=part.id||'';
        return {index:part.index,type,id:label,
          value:type==='D'?(part.kind==='LED'?'DRED':''):part.text||part.value_hint?.text||'',
          pins:points.map(p=>p?.net||''),points:points.map(p=>p?.point||null),
          conflict:!!part.terminal_conflict};
      })};
    initial=JSON.stringify(state);
    current=0;
    const wires=[...new Set(report.wires.map(w=>w.net).filter(Boolean))];
    $('#edit-wires').replaceChildren(...wires.map(w=>new Option(w,w)));
    panel.hidden=false;
    render(false);
  }
  function field(parent,label,value,set,wire=false) {
    const row=document.createElement('label'), input=document.createElement('input');
    row.textContent=label;
    input.value=value;
    input.maxLength=32;
    if (wire) input.setAttribute('list','edit-wires');
    input.oninput=()=>{
      change(()=>set(input.value.trim()),false);
      $('#edit-undo').disabled=false;
      if (state.parts[current]) picker.options[current].text=title(state.parts[current]);
    };
    row.append(input);
    parent.append(row);
    if (wire) {
      const button=document.createElement('button');
      button.textContent='Pick '+label+' on map';
      button.setAttribute('aria-pressed','false');
      button.onclick=()=>{
        const old=pick;
        for (const b of panel.querySelectorAll('[aria-pressed]')) b.setAttribute('aria-pressed','false');
        pick=old===set?null:set;
        button.setAttribute('aria-pressed',String(!!pick));
        status.textContent=pick?'Select a wire on the drawing or type its name.':'';
        if (pick) {
          $('#inspection-wires').checked=true;
          select(null);
          map.scrollIntoView({block:'center'});
        }
      };
      parent.append(button);
    }
  }
  function title(p) {
    return (p.id||'#'+(p.index||'new'))+' · '+(p.type==='?'?report.components[p.index-1]?.kind:p.type);
  }
  function render(focus=true) {
    const fields=$('#edit-fields'), ports=$('#edit-ports'), parts=state.parts;
    fields.replaceChildren();
    ports.replaceChildren();
    current=Math.max(0,Math.min(parts.length-1,current));
    picker.replaceChildren(...parts.map((p,i)=>new Option(title(p),i)));
    picker.selectedIndex=parts.length?current:-1;
    $('#edit-remove').disabled=!parts.length;
    $('#edit-undo').disabled=!undo.length;
    const p=parts[current];
    if (p) {
      const type=document.createElement('select');
      type.setAttribute('aria-label','Part type');
      for (const k of ['?',...Object.keys(roles)]) type.add(new Option(k==='?'?'Unmodeled':k,k));
      type.value=p.type;
      type.onchange=()=>change(()=>{
        p.type=type.value;
        p.pins=(roles[p.type]||[]).map(()=> '');
        p.points=[];
        p.value='';
        p.conflict=false;
      });
      fields.append(type);
      field(fields,'Designator',p.id,v=>p.id=v.toUpperCase());
      if (p.type!=='O') field(fields,p.type==='D'?'Diode model':'Value',p.value,v=>p.value=v);
      p.pins.forEach((net,i)=>field(fields,roles[p.type]?.[i]||'Pin '+(i+1),net,v=>{
        p.pins[i]=v;
        if (p.conflict) {
          p.reassigned??=[];
          p.reassigned[i]=true;
          if (p.pins.every((_,k)=>p.reassigned[k])) p.conflict=false;
        }
      },true));
    }
    state.ports.forEach((value,i)=>field(ports,['Input','Output','Ground'][i],value,v=>state.ports[i]=v,true));
    if (focus) select(p?.index?report.components[p.index-1]:null);
  }
  picker.onchange=()=>{pick=null;current=picker.selectedIndex;render();};
  $('#edit-add').onclick=()=>change(()=>{
    current=state.parts.length;
    state.parts.push({type:'R',id:'',value:'',pins:['',''],points:[]});
  });
  $('#edit-remove').onclick=()=>change(()=>state.parts.splice(current,1));
  $('#edit-undo').onclick=()=>{
    invalidate();
    ({state,current}=JSON.parse(undo.pop()));
    render();
  };
  $('#edit-reset').onclick=()=>change(()=>state=JSON.parse(initial));
  map.addEventListener('click',event=>{
    const {net,symbol}=event.target.dataset;
    if (pick && net) {
      const set=pick;
      change(()=>set(net));
    } else if (symbol && !pick) {
      const index=state.parts.findIndex(p=>p.index===+symbol);
      if (index<0) return;
      panel.open=true;
      current=index;
      render();
    }
  });
  function overlay(entry) {
    if (!entry || !state) return;
    const i=state.parts.findIndex(p=>p.index===entry.index);
    if (i<0) return;
    if (i!==current) {current=i;pick=null;render(false);}
    if (!panel.open) return;
    const p=state.parts[i];
    p.points.forEach((point,j)=>{
      if (!point || !p.pins[j]) return;
      const [x,y]=point;
      const line=report.wires.find(w=>w.net===p.pins[j])?.line;
      if (!line) return;
      const [a,b,u,v]=line, t=Math.min(1,Math.max(0,((x-a)*(u-a)+(y-b)*(v-b))/((u-a)**2+(v-b)**2||1)));
      markInk('line',{x1:x,y1:y,x2:a+t*(u-a),y2:b+t*(v-b),stroke:'#b42571','stroke-width':2,
        'stroke-dasharray':'4 2','pointer-events':'none','vector-effect':'non-scaling-stroke'},map);
    });
  }
  function netlist() {
    const wires=state.ports.map(v=>v.toLowerCase());
    if (!state.parts.length || state.parts.length>32) throw Error('Review between 1 and 32 components.');
    if (new Set(wires).size!==3) throw Error('Choose three distinct port wires.');
    const nets=new Map(wires.map((name,i)=>[name,['in','out','0'][i]])), names=new Set();
    const rows=state.parts.map(p=>{
      if (p.conflict) throw Error('Conflicting terminal marks on '+title(p)+'. Reassign every pin.');
      if (!roles[p.type]) throw Error('Review type and polarity for '+title(p)+'.');
      if (!/^[RCLOD][A-Z0-9_]+$/.test(p.id) || !p.id.startsWith(p.type) || names.has(p.id))
        throw Error('Use a unique '+p.type+' designator for '+title(p)+'.');
      names.add(p.id);
      const pins=p.pins.map(value=>{
        const name=value.toLowerCase();
        if (!/^[a-z0-9_]+$/.test(name)) throw Error('Check both ends of '+p.id+'.');
        if (!nets.has(name)) nets.set(name,'n'+nets.size);
        return nets.get(name);
      });
      if (p.type!=='O' && (pins[0]===pins[1] || !/^[a-zA-Z0-9.µμΩ,]+$/.test(p.value)))
        throw Error('Check the value and connections of '+p.id+'.');
      return [p.id,...pins,...(p.type==='O'?[]:[p.value.replace(',','.')])].join(' ');
    });
    return '.netlist\n'+rows.join('\n')+'\n.end';
  }
  confirm.onchange=()=>{
    if (!confirm.checked) invalidate();
    else check.disabled=false;
  };
  check.onclick=async()=>{
    const task=pending=new AbortController();
    check.disabled=confirm.disabled=true;
    status.textContent='Checking the graph and compiled output at 48 kHz…';
    try {
      const net=netlist();
      const input=state.parts.some(p=>p.type==='D')?sweep:impulse;
      const baseline=simulate(net,input);
      const response=await fetch(mount+'/analyze',{method:'POST',body:net,signal:task.signal,
        headers:{'Content-Type':'text/plain'}});
      if (!response.ok) throw Error((await response.text()).slice(0,200));
      const result=await response.json();
      if (pending!==task) return;
      const output=compiledFilter(result,1).render(input);
      let error=0;
      for (let i=0;i<input.length;i++) error=Math.max(error,Math.abs(output[i]-baseline[i]));
      if (!(error<=1e-6)) throw Error('Compiled OUT differs from the browser solver.');
      if (playing) $('#play').click();
      clearReferenceResult();
      if (!load(net,null,null,'Reviewed drawing · page '+report.page)) throw Error($('#msg').textContent);
      selectTab('overview-tab');
      verified={source:result.source,netlist:net,peak_error_V:error,samples:input.length};
      $('#edit-vult').disabled=false;
      status.textContent='Browser and compiled OUT agree within '+error.toExponential(2)+' V. Hardware unverified.';
      music.open();
    } catch(error) {
      if (pending===task) status.textContent='Review blocked. '+error.message;
    } finally {
      if (pending===task) {pending=null;confirm.disabled=false;check.disabled=!confirm.checked;}
    }
  };
  $('#edit-json').onclick=()=>{
    const data={sha256:report.sha256,page:report.page,...state,verified};
    downloadBlob(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),'corrected-circuit.json');
  };
  $('#edit-vult').onclick=()=>{if (verified) downloadVult(verified.source,'reviewed.vult');};
  return {invalidate,open,clear,overlay};
})();

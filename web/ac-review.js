// A second inspection on the server binds the review to the original file.
const acReview = (() => {
  const panel=$('#ac-review'), form=$('#ac-form'), parts=$('#ac-parts');
  const drive=$('#ac-drive'), output=$('#ac-out'), confirm=$('#ac-confirm');
  const run=$('#ac-run'), save=$('#ac-save'), vult=$('#ac-vult'), status=$('#ac-status');
  const probes=$('#ac-probes'), frequency=$('#ac-frequency'), results=$('#ac-rows');
  const play=$('#ac-play');
  let pending;

  function compare(result) {
    frequency.replaceChildren(...result.analog_hz.map((hz,i)=>new Option(hz+' Hz',i)));
    frequency.value=String(result.analog_hz.indexOf(result.frequency_hz));
    function render() {
      results.replaceChildren();
      for (const [net,reading] of Object.entries(result.probes)) {
        const [real,imag]=reading.transfer[frequency.value];
        const magnitude=Math.hypot(real,imag);
        const row=results.insertRow();
        const label=document.createElement('th');
        label.scope='row';
        label.textContent=net+(net===result.output_net?' · Vult':'');
        row.append(label);
        row.insertCell().textContent=magnitude?(20*Math.log10(magnitude)).toFixed(2):'−∞';
        row.insertCell().textContent=magnitude?(Math.atan2(imag,real)*180/Math.PI).toFixed(2):'—';
      }
    }
    frequency.onchange=render;
    render();
    probes.hidden=false;
  }

  function invalidate() {
    pending?.abort();
    pending=null;
    confirm.checked=false;
    run.disabled=false;
    play.hidden=save.hidden=vult.hidden=true;
    play.onclick=save.onclick=vult.onclick=null;
    status.textContent='';
    probes.hidden=true;
    frequency.onchange=null;
    results.replaceChildren();
  }

  function clear() {
    invalidate();
    panel.hidden=true;
    panel.open=false;
    form.onsubmit=form.oninput=drive.onchange=null;
    parts.replaceChildren();
    form.reset();
    $('#ac-ground').textContent='';
  }

  function choices(select, wires) {
    select.replaceChildren(new Option('Choose wire',''), ...wires.map(w=>new Option(w,w)));
    select.value='';
  }

  function show(file,report,focus) {
    clear();
    const components=report.components;
    const kinds={'source candidate':['V','V'],resistor:['R','Ω'],inductor:['L','H'],capacitor:['C','F']};
    const sources=components.filter(item=>item.kind==='source candidate');
    if (sources.length!==1 || components.length<3 || components.length>33 ||
        components.some(item=>!Object.hasOwn(kinds,item.kind))) return;
    panel.hidden=false;
    form.hidden=true;
    const nets=new Map();
    const help=$('#ac-help');
    help.textContent='AC export needs two connected pins per device and continuous wires. Check the gaps and terminal marks.';
    if (report.possible_gaps.length) return;
    for (const item of components) {
      if (item.pins?.length!==2 || !item.pins.every(p=>p.net) || item.pins[0].net===item.pins[1].net) return;
      for (const pin of item.pins) nets.set(pin.net,1+(nets.get(pin.net)||0));
    }
    if ([...nets.values()].some(count=>count<2)) return;
    const sourcePins=sources[0].pins.map(pin=>pin.net);
    const outputs=[...nets.keys()].filter(net=>!sourcePins.includes(net));
    if (!outputs.length || outputs.length>12) {
      help.textContent='Choose a circuit with 1–12 wire groups besides the source terminals.';
      return;
    }
    form.hidden=false;
    help.textContent='Inspect each numbered part before entering its value. Use positive SI values or signed reactance at the stated frequency (+L, −C). The negative source terminal is ground. Validation leaves the active simulation unchanged.';
    const hints=report.ac_anchor_hints;
    if (hints) {
      help.textContent+=' Check suggested wires · IN '+hints.input+' · ground '+hints.ground+' · OUT '+hints.output+'.';
    }
    choices(drive,sourcePins);
    choices(output,outputs);
    const ground=()=>sourcePins.find(w=>w!==drive.value);
    drive.onchange=()=>$('#ac-ground').textContent=drive.value?'Ground · '+ground():'';
    const rows=components.map(item=>{
      const [prefix,unit]=kinds[item.kind];
      const name=prefix+item.index;
      const row=document.createElement('div');
      row.className='ac-grid';
      const button=document.createElement('button');
      button.type='button';
      button.textContent='Inspect #'+item.index+' · '+item.pins.map(p=>p.net).join(' / ');
      button.onclick=()=>focus(item);
      const label=document.createElement('label'), input=document.createElement('input');
      input.type='number';
      input.step='any';
      input.required=true;
      input.id='ac-value-'+item.index;
      const reactive=prefix==='L' || prefix==='C';
      label.append(name+' · '+(prefix==='V'?'Source amplitude':item.kind)+(reactive?'':' ('+unit+')'),input);
      row.append(button,label);
      let mode;
      if (reactive) {
        const units=document.createElement('label');
        mode=document.createElement('select');
        mode.append(new Option(unit,'si'),new Option('Reactance (Ω)','x'));
        units.append(name+' unit',mode);
        row.append(units);
      }
      parts.append(row);
      return ()=>{
        const reactance=mode?.value==='x';
        const entry={kind:item.kind,pins:item.pins,name,value:reactance?null:input.valueAsNumber};
        if (reactance) entry.reactance_ohm=input.valueAsNumber;
        if (prefix==='V') entry.first=drive.value;
        return [item.index,entry];
      };
    });
    form.oninput=event=>{if (event.target!==confirm || !confirm.checked) invalidate();};
    form.onsubmit=async event=>{
      event.preventDefault();
      if (pending || !confirm.checked) return;
      const request=pending=new AbortController();
      run.disabled=true;
      status.textContent='Checking the drawing, ngspice response and compiled Vult…';
      const review={page:report.page,sha256:report.sha256,parts:Object.fromEntries(rows.map(read=>read())),
        ground:ground(),output:output.value,frequency_hz:$('#ac-hz').valueAsNumber,
        phase_deg:$('#ac-phase').valueAsNumber,confirmed:true};
      const packet=new Blob([JSON.stringify(review)]);
      try {
        const response=await fetch(mount+'/schematic-ac',{method:'POST',signal:request.signal,
          headers:{'Content-Type':'application/octet-stream; review-bytes='+packet.size},body:new Blob([packet,file])});
        if (!response.ok) throw Error(await response.text());
        const {vult:source,...result}=await response.json();
        if (pending!==request) return;
        if (!source || result.sha256!==review.sha256 || result.page!==review.page)
          throw Error('The validation does not match this page.');
        const [real,imag]=result.output_volts;
        status.textContent='Passed · '+result.analog_hz.length+' frequencies · '+result.frequency_hz+
          ' Hz output '+real.toPrecision(5)+(imag<0?' − j':' + j')+Math.abs(imag).toPrecision(5)+
          ' V · Maximum complex error against ngspice · Nodal '+result.max_nodal_error.toExponential(2)+
          ' · Vult at mapped frequencies '+result.max_vult_error.toExponential(2);
        compare(result);
        save.onclick=()=>downloadBlob(new Blob([JSON.stringify({review,...result},null,2)],
          {type:'application/json'}),'ac-validation.json');
        vult.onclick=()=>downloadBlob(new Blob([source],{type:'text/plain'}),'reviewed-ac.vult');
        play.onclick=()=>{
          const net=result.netlist;
          $('#close-inspection').click();
          clearReferenceResult();
          if (load(net,null,null,'Reviewed AC · '+result.output_net)) {
            selectTab('overview-tab');
            music.open();
          }
        };
        play.hidden=save.hidden=vult.hidden=false;
      } catch(error) {
        if (request===pending) {
          run.disabled=false;
          status.textContent='Export blocked. '+error.message;
        }
      } finally {
        if (request===pending) pending=null;
      }
    };
  }
  return {clear,show,invalidate};
})();

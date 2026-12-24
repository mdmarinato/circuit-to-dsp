// Evidence stays separate from the active simulation until a supported review succeeds.
const schematicInspection = (() => {
  const panel = $('#drawing-inspection'), trigger = $('#inspect-upload');
  const page = $('#inspection-page'), save = $('#save-inspection');
  const map = $('#inspection-map'), filter = $('#inspection-filter');
  let file, pending, report, selected;
  let requestedPage=1;
  const rasterMode=data=>!['vector','KiCad'].includes(data.mode);
  const nativeNext='Then choose a verified KiCad XML or supported SPICE netlist with Import circuit.';
  const imageNext='For a board photo, get the matching schematic or netlist; hidden traces are not visible.';

  function close() {
    acReview.invalidate();
    drawingEditor.invalidate();
    pending?.abort();
    pending = null;
    panel.hidden = true;
    trigger.setAttribute('aria-expanded','false');
  }
  function reset() {
    close();
    drawingEditor.clear();
    acReview.clear();
    trigger.hidden = true;
    file = report = selected = null;
    requestedPage=1;
    map.replaceChildren();
    $('#inspection-items').replaceChildren();
    $('#inspection-body').hidden = save.hidden = $('#inspection-pages').hidden = true;
    filter.value = '';
  }
  function draw() {
    if (!report) return;
    const [x,y,u,v] = report.bounds;
    const bounds = [x,y,u-x,v-y];
    const active = new Set((selected?.pins || []).map(pin=>pin.net).filter(Boolean));
    map.replaceChildren();
    markInk('image',{x,y,width:u-x,height:v-y,preserveAspectRatio:'none',
      href:'data:image/png;base64,'+report.preview},map);
    if (selected) {
      const [a,b,c,d] = selected.box;
      const size = Math.min(Math.max(u-x,v-y),Math.max(c-a,d-b,16)*5);
      map.setAttribute('viewBox',[(a+c-size)/2,(b+d-size*.7)/2,size,size*.7].join(' '));
    } else map.setAttribute('viewBox',bounds.join(' '));
    function mark(shape,attrs) {
      markInk(shape,{fill:'none','vector-effect':'non-scaling-stroke',...attrs},map);
    }
    if ($('#inspection-wires').checked) {
      const feedback=report.feedback_evidence;
      if(feedback?.status==='return_path_only'){
        mark('polyline',{points:feedback.path.map(point=>point.join(',')).join(' '),
          stroke:feedback.return_input==='inverting'?'#087d5b':'#b32b19','stroke-width':3,
          'stroke-dasharray':'5 2','data-feedback-witness':'true'});
      }
      for (const {line:[x1,y1,x2,y2],net} of report.wires) {
        const on = active.has(net);
        mark('line',{x1,y1,x2,y2,stroke:on?'#b73707':'#1265b0','stroke-width':on?3:1,
          opacity:on?1:.55,'data-net':net});
      }
    }
    if ($('#inspection-marks').checked) {
      for (const {type,point:[cx,cy]} of report.contacts) {
        if (type==='ambiguous crossing') {
          mark('circle',{cx,cy,r:5,stroke:'#b32b19','stroke-width':2,fill:'none'});
          continue;
        }
        const joined = type==='junction';
        mark('circle',{cx,cy,r:2,stroke:joined?'#06643c':'#104ca6',fill:joined?'#159463':'none'});
      }
      for (const {point:[cx,cy]} of report.possible_gaps)
        mark('circle',{cx,cy,r:4,stroke:'#b32b19','stroke-width':2});
    }
    for (const port of report.ports) {
      if (selected && !active.has(port.net)) continue;
      const [cx,cy] = port.point || [port.box[0],port.box[3]];
      mark('rect',{x:cx-2,y:cy-2,width:4,height:4,stroke:'#77430e',fill:'#ffc35b'});
    }
    for (const item of selected?[selected]:report.components) {
      for (const box of selected?[item.box,item.label_box,item.value_box,item.value_hint?.box]:[item.box]) {
        if (!box) continue;
        const [a,b,c,d] = box;
        mark('rect',{x:a,y:b,width:c-a,height:d-b,stroke:box===item.box?'#723ac9':'#ad4107',
          'data-symbol':item.index,'pointer-events':'all','stroke-width':selected?2:1});
      }
    }
    const namedPins=selected?.pins?.length && selected.pins.every(pin=>pin.role);
    if ((selected?.pins?.length===2 || namedPins) && $('#inspection-wires').checked) {
      const chip = namedPins && selected.pins.length===16;
      const font = map.viewBox.baseVal.width / (chip?64:38);
      for (const {point:[cx,cy],net,role} of selected.pins) {
        const side = chip ? (Number(role)<=8?-1:1) : role==='gate'?-1:0;
        const y = side ? cy+font*.32 : cy+(role==='source'?1.4:-.7)*font;
        mark('circle',{cx,cy,r:font*.35,fill:net?'#b73707':'#993e73',stroke:'white','stroke-width':1});
        mark('text',{x:cx+side*font*.85,y,'font-size':font,'font-weight':700,
          'text-anchor':side<0?'end':side>0?'start':'middle',
          'paint-order':'stroke',stroke:'white','stroke-width':3,fill:'#17291f'});
        map.lastElementChild.textContent=(role?role+' · ':'')+(net||'?');
      }
    }
    drawingEditor.overlay(selected);
    $('#inspection-detail').textContent = selected
      ? [selected.id||'Unlabelled',selected.kind,selected.text,selected.evidence,
          selected.value_hint && 'Check reading '+selected.value_hint.text,
          selected.polarity_hint && 'Check '+selected.polarity_hint.mark+' at '+selected.polarity_hint.first,
          selected.pins?.length?'Pin groups '+selected.pins.map(p=>(p.role?p.role+' · ':'')+(p.net||'unresolved')).join(' / '):'Pins unresolved']
          .filter(Boolean).join(' · ')
      : 'Choose a row to magnify the symbol or label. Check candidates against the original source before use.';
  }
  function list() {
    const items = $('#inspection-items');
    items.replaceChildren();
    for (const entry of report.components) {
      const label = [entry.id||'#'+entry.index,entry.kind,entry.text,entry.value_hint && entry.value_hint.text+'?'].filter(Boolean).join(' · ');
      if (!label.toLowerCase().includes(filter.value.trim().toLowerCase())) continue;
      const button=document.createElement('button'), evidence=document.createElement('small');
      button.type='button';
      button.textContent=label;
      evidence.textContent=entry.evidence;
      button.append(evidence);
      button.setAttribute('aria-pressed',String(entry===selected));
      button.onclick=()=>{
        selected=entry;
        items.querySelector('[aria-pressed="true"]')?.setAttribute('aria-pressed','false');
        button.setAttribute('aria-pressed','true');
        draw();
      };
      items.append(button);
    }
    if (!items.childElementCount) items.textContent='No matching components.';
  }
  async function inspect(number) {
    requestedPage=number;
    drawingEditor.clear();
    acReview.clear();
    pending?.abort();
    const request=pending=new AbortController();
    selected=report=null;
    save.hidden=$('#inspection-body').hidden=true;
    filter.value='';
    const message=$('#inspection-summary');
    message.textContent='Reading inspection candidates…';
    let sourceType, rejected=false;
    try {
      sourceType=uploadType(file);
      const response=await fetch(mount+'/schematic-review?page='+number,{
        method:'POST',body:file,signal:request.signal,headers:{'Content-Type':sourceType}
      });
      if (!response.ok) {
        rejected=response.status===422;
        throw Error(await response.text());
      }
      const data=await response.json();
      if (pending!==request) return;
      report=data;
      drawingEditor.open(data,entry=>{
        selected=entry;
        filter.value='';
        list();
        draw();
      });
      acReview.show(file,data,entry=>{
        selected=entry;
        filter.value='';
        list();
        draw();
        map.scrollIntoView({block:'center'});
      });
      page.replaceChildren(...Array.from({length:data.pages},(_,i)=>new Option(i+1,i+1)));
      page.value=data.page;
      $('#inspection-pages').hidden=data.pages===1;
      const geometry=sourceType.startsWith('image/') || rasterMode(data);
      const groups=geometry?'Geometry groups':'Candidate wire groups';
      $('#inspection-groups-label').textContent=groups;
      $('#inspection-marks-label').textContent=geometry?'Overlay markers':'Candidate junctions and gaps';
      map.setAttribute('aria-label',geometry?'Image with detected shape candidates':'Schematic with candidate connections');
      $('#inspection-legend').textContent=geometry ?
        'Lines and rings show detected shapes, not electrical connections.' :
        'Lines show candidate wires. Green dots, blue rings and red rings mark possible joins, crossings and gaps.';
      if(data.ports.length)$('#inspection-legend').textContent+=' Gold squares flag possible port or supply labels.';
      message.textContent=(geometry?'Image-based candidates':data.mode)+' · '+data.components.length+
        ' component candidates · '+new Set(data.wires.map(w=>w.net)).size+' '+groups.toLowerCase()+
        ' · '+data.possible_gaps.length+' detected gap candidates. '+
        (data.possible_gaps.length===0?'No detected gaps does not verify continuity. ':'')+
        'Review only. The simulation is unchanged.';
      if(data.feedback_evidence?.status==='return_path_only'){
        const negative=data.feedback_evidence.return_input==='inverting';
        message.textContent+=' Visible output return to '+(negative?'− (inverting)':
          '+ (non-inverting)')+' input. '+(negative?'Remaining wiring and values unverified.':
          'Do not use this as a negative-feedback circuit.');
      }
      $('#inspection-ports').textContent='Port and supply label candidates · '+
        ([...new Set(data.ports.map(p=>p.label))].join(', ')||'none detected');
      const needsConnections='Confirm pin-to-net connections, component values and IN, OUT and ground in the original source.';
      $('#inspection-next').textContent=sourceType.startsWith('image/') ?
        'A picture cannot confirm circuit connectivity. '+imageNext+' '+needsConnections+' '+nativeNext :
        data.mode==='passive scan' && !$('#open-manual-review').hidden ?
        'If every connection and value is legible, use Open Manual review below the uploaded file to confirm the supported passive drawing. Otherwise, confirm the source first. '+nativeNext :
        'The candidates alone are not an exportable circuit. '+needsConnections+' '+nativeNext;
      save.hidden=$('#inspection-body').hidden=false;
      list();
      draw();
    } catch(error) {
      if (request===pending) {
        message.textContent='Inspection failed. '+error.message;
        if (rejected) message.textContent+=' '+(sourceType.startsWith('image/') ? imageNext :
          'If a clearer drawing is unavailable, confirm connections in the original source.')+' '+nativeNext;
      }
    } finally {
      if (request===pending) pending=null;
    }
  }
  save.onclick=()=>{
    const {preview,...evidence}=report;
    downloadBlob(new Blob([JSON.stringify(evidence,null,2)],{type:'application/json'}),
      'schematic-review-page-'+report.page+'.json');
  };
  trigger.onclick=()=>{
    panel.hidden=false;
    trigger.setAttribute('aria-expanded','true');
    $('#inspection-title').focus();
    if (!report && !pending) inspect(requestedPage);
  };
  $('#close-inspection').onclick=()=>{close();trigger.focus();};
  page.onchange=()=>inspect(page.value);
  $('#inspection-wires').onchange=$('#inspection-marks').onchange=draw;
  $('#inspection-fit').onclick=()=>{selected=null;list();draw();};
  filter.oninput=list;
  return {reset,offer(source){file=source;trigger.hidden=false;}};
})();

/* Binding a catalog source claim is deliberately narrower than playing a model.
 * No uploaded netlist, display title, or matching simulation can establish it. */
function modelSourceFingerprint(components, nodes) {
  if (!Array.isArray(components) || !components.length || !Array.isArray(nodes)) return null;
  const facts=[];
  for (const part of components) {
    if(!part || typeof part.n !== 'string' || !['R','C','L','O','D'].includes(part.k)) return null;
    const pins = part.k==='O'?[part.o,part.a,part.b]:[part.a,part.b];
    if (pins.some(i=>!Number.isInteger(i)||typeof nodes[i]!=='string')) return null;
    let value = null;
    if (part.k==='D') {
      if(typeof part.model!=='string'||!part.model)return null;
      value=part.model;
    } else if(part.k!=='O') {
      if(!Number.isFinite(part.v)||!Number.isFinite(part.v0))return null;
      value=[part.v,part.v0];
    }
    facts.push([part.n,part.k,pins.map(i=>nodes[i]),value]);
  }
  return JSON.stringify(facts);
}

function createSourceCompletenessTracker() {
  let binding=null;
  let invalidated=false;
  function reset() { binding=null; invalidated=false; }
  function bind(item, catalog, originalText, fingerprint) {
    reset();
    if (!Array.isArray(catalog)||!catalog.includes(item)||typeof item?.netlist!=='string'
        ||item.netlist!==originalText||typeof fingerprint!=='string'||!fingerprint)return;
    if(item.source_completeness==='source_graph_verified'
       && ['authored-ideal','authored-text','external-native'].includes(item.complete_source_kind)){
      binding={kind:item.complete_source_kind,fingerprint,verified:true};
    }else if(item.source_completeness==='partial'){
      binding={kind:'partial',fingerprint,verified:false};
    }
  }
  function update(fingerprint, ready=true) {
    if(binding && (!ready || fingerprint!==binding.fingerprint))invalidated=true;
    if(invalidated)return {state:'modified',text:'Circuit changed or invalidated. Original-source completeness does not apply; reload the catalog source to restore its evidence.'};
    if(!binding)return {state:'unverified',text:'Original-source completeness not certified for this circuit.'};
    if(!binding.verified)return {state:'partial',text:'Partial catalog source reference. Hardware unmeasured.'};
    return {state:'verified',text:binding.kind==='authored-ideal'
      ? 'Complete authored ideal source graph, original catalog model loaded. Hardware unmeasured.'
      : binding.kind==='authored-text'
        ? 'Complete authored ideal text definition, original nominal model loaded. Hardware unmeasured.'
        : 'Complete external source graph, original catalog model loaded. Hardware unmeasured.'};
  }
  return {bind,reset,update};
}

if(typeof module!=='undefined' && module.exports)module.exports={modelSourceFingerprint,createSourceCompletenessTracker};

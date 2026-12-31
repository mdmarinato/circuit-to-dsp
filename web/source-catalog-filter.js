/* Local-only enhancement; all evidence remains readable with JS disabled. */
(function(root){
 "use strict";
 function matches(record,{query="",source="",state=""}={}){
  if(source&&record.source!==source)return false;
  if(state&&record.state!==state)return false;
  const q=query.trim().toLowerCase();
  return !q||record.text.toLowerCase().includes(q);
 }
 function mount(doc){
  const controls=doc.getElementById("catalog-filter");
  if(!controls)return;
  const cards=Array.from(doc.querySelectorAll("details[data-state]"));
  const query=doc.getElementById("catalog-query"),source=doc.getElementById("catalog-source"),state=doc.getElementById("catalog-state");
  const selection=doc.getElementById("catalog-selection"),empty=doc.getElementById("catalog-empty");
  const records=cards.map(card=>({source:card.dataset.source,state:card.dataset.state,text:card.textContent}));
  function update(){
   const filter={query:query.value,source:source.value,state:state.value};
   let count=0;
   cards.forEach((card,i)=>{const visible=matches(records[i],filter);card.hidden=!visible;if(visible)count++;});
   for(const section of doc.querySelectorAll("main section")){
    section.hidden=!Array.from(section.querySelectorAll("details[data-state]")).some(card=>!card.hidden);
   }
   selection.textContent=count+" of "+cards.length+" registered cases shown";
   empty.hidden=count!==0;
  }
  query.addEventListener("input",update);source.addEventListener("change",update);state.addEventListener("change",update);
  doc.getElementById("catalog-clear").addEventListener("click",()=>{query.value="";source.value="";state.value="";update();});
  controls.hidden=false;update();
 }
 if(typeof module!=="undefined"&&module.exports)module.exports={matches,mount};
 else if(root.document)mount(root.document);
})(typeof globalThis==="undefined"?this:globalThis);

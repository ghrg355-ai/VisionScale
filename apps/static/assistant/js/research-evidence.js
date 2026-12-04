"use strict";
(() => {
 let nextId=0;
 function line(parent,tag,text){const node=document.createElement(tag);node.textContent=text;parent.append(node);return node}
 function quote(parent,entry,label){
  const field=line(parent,'section','');
  line(field,'strong',label+' · Source '+entry.reference+': '+entry.title);
  const link=document.createElement('a');
  try{const url=new URL(entry.url);if(url.protocol==='https:'&&!url.username&&!url.password){link.href=url.href;link.rel='noopener noreferrer';link.target='_blank';link.textContent='Open source';field.append(link)}}catch{}
  line(field,'blockquote',entry.quote);
  return field;
 }
 async function show(id,area,request){
  const base='/api/research/drafts/'+encodeURIComponent(id);
  const {result}=await request(base);
  if(!area.isConnected)return;
  area.replaceChildren();
  line(area,'p','Research evidence for review. Source claims and agreement are not verified.');
  const claims=result.draft.report.claims||[];
  if(!claims.length){
   line(area,'p','No selectable claims were found in the saved evidence.');
   for(const s of result.sources)quote(area,{...s,quote:s.text.slice(0,600)},'Saved excerpt');
   return;
  }
  const prompt=line(area,'label','Compare a saved claim');
  const selector=document.createElement('select');selector.id='research-evidence-claim-'+(++nextId);prompt.htmlFor=selector.id;area.append(selector);
  const output=line(area,'div','');output.setAttribute('aria-live','polite');
  const names={matching_wording:'Matching wording, not independent agreement',related_wording:'Related wording, not verified',different_numbers_in_related_wording:'Different numbers in related wording'};
  for(const {candidate} of claims){const option=line(selector,'option','Source '+candidate.reference+': '+candidate.quote.slice(0,100));option.value=candidate.candidate_id}
  async function compare(){
   const requested=selector.value;output.textContent='Comparing saved passages…';
   try{
    const {comparison:c}=await request(base+'/comparison?claim='+encodeURIComponent(requested));
    if(!output.isConnected||selector.value!==requested)return;
    output.replaceChildren();quote(output,c.origin,'Original candidate');
    for(const e of c.nearby)quote(output,e,names[e.signal]||'Related excerpt');
    for(const e of c.proposed_relations){
      const row=quote(output,e,'Unreviewed proposal: '+e.proposed_relation);
      line(row,'p',e.rationale);
    }
    for(const reason of c.warnings)line(output,'p',reason);
    if(c.possible_dependencies.length)line(output,'p','Some sources may share ownership or republish text. Independence has not been established.');
    const use=line(output,'button','Prepare AI comparison');use.type='button';
    const notice=line(output,'p','');notice.setAttribute('role','status');
    use.onclick=()=>{
      const rows=[c.origin,...c.nearby,...c.proposed_relations].slice(0,5).map(e=>({
        source:e.reference,title:e.title.slice(0,80),quote:e.quote.slice(0,210),status:e.signal||e.proposed_relation||'original'
      }));
      const prefix='Compare this saved claim using only the cited excerpts below. Identify uncertainty; do not browse.\n';
      while(rows.length>1&&(prefix+JSON.stringify(rows)).length>1950)rows.pop();
      notice.textContent=window.visionEvidenceChat.prepare(prefix+JSON.stringify(rows));
    };
   }catch{if(output.isConnected&&selector.value===requested)output.textContent='Could not compare the saved evidence.'}
  }
  selector.addEventListener('change',compare);await compare();
 }
 window.visionResearchEvidence=Object.freeze({show});
})();

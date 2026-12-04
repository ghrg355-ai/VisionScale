const q=s=>document.querySelector(s);let cid=null,busy=false,conversations=[],pins=new Set();const recentExports=new Map();let chatRevision=0,collabEnabled=false;function renderCollaboration(enabled){collabEnabled=enabled===true;q('#ai-collaboration').checked=collabEnabled;q('#ai-collaboration').disabled=!cid}async function api(path,method='GET',data){const r=await fetch(path,{method,headers:{'Content-Type':'application/json','X-Vision-Request':'1'},body:data===undefined?undefined:JSON.stringify(data)});const d=await r.json();if(!r.ok)throw Error(d.error||'Request failed');return d}function bubble(text,admin=false,stamp='',label=''){const e=document.createElement('div');e.className='bubble'+(admin?' admin':'');if(label){const tag=document.createElement('strong');tag.textContent=label;e.append(tag)}const parts=String(text).split('\x60\x60\x60');parts.forEach((part,i)=>{const node=document.createElement(i%2?'pre':'div');node.textContent=part;e.append(node)});if(stamp){const time=document.createElement('small');time.textContent=stamp+' UTC';e.append(time)}if(!admin){const copy=document.createElement('button');copy.textContent='Copy';copy.onclick=async()=>{try{await navigator.clipboard.writeText(text);q('#status').textContent='Copied'}catch(err){fail(err)}};e.append(copy);const listen=document.createElement('button');listen.type='button';listen.textContent='Listen locally';listen.onclick=()=>window.visionLocalVoice?.speak(String(text));e.append(listen)}q('#messages').append(e);e.scrollIntoView({block:'end'})}async function openChat(id){if(busy)return;if(cid!==id)window.visionLocalVoice?.stop();cid=id;const revision=++chatRevision;resetAttachments();closeUpgradeForm();const d=await api('/api/conversations/'+id+'/messages');if(cid!==id||revision!==chatRevision)return;renderCollaboration(d.collaboration_enabled);syncSignature=JSON.stringify(d.messages);q('#messages').replaceChildren();for(const m of d.messages){renderExchange(m)}await renderProposals(id);await refreshUpgradeDrafts(id)}async function list(){const [d,p]=await Promise.all([api('/api/conversations'),api('/api/assistant/pins')]);conversations=d.conversations;pins=new Set(p.pins);draw()}function draw(){q('#chats').replaceChildren();const term=q('#search').value.toLowerCase();for(const c of conversations.filter(x=>Boolean(x.archived)===q('#archived').checked&&x.title.toLowerCase().includes(term)).sort((a,b)=>Number(pins.has(b.id))-Number(pins.has(a.id)))){const row=document.createElement('div');row.className='chatrow';const btn=document.createElement('button');btn.textContent=c.title;btn.onclick=()=>openChat(c.id).catch(fail);const pin=document.createElement('button');pin.textContent=pins.has(c.id)?'Unpin':'Pin';pin.onclick=async()=>{try{await api('/api/assistant/pins','PATCH',{conversation_id:c.id,pinned:!pins.has(c.id)});await list()}catch(e){fail(e)}};row.append(btn,pin);q('#chats').append(row)}}function fail(e){q('#status').textContent=e.message}q('#new').onclick=async()=>{if(busy)return;try{const title=window.prompt('Conversation title');if(!title)return;const d=await api('/api/conversations','POST',{title});await list();await openChat(d.id)}catch(e){fail(e)}};q('#composer').onsubmit=async e=>{e.preventDefault();if(busy)return;if(!cid){fail(Error('Create or select a conversation first'));return}busy=true;q('#send').disabled=true;const prompt=q('#prompt').value,mode=q('#mode').value,personality=q('#personality-choice').value,everydaySkill=q('#everyday-skill').value;try{q('#status').textContent='Processing…';if(mode==='chat'){const intent=everydaySkill?{confirmation_required:false}:await api('/api/assistant/interpret','POST',{prompt,conversation_id:cid});if(intent.confirmation_required){if(!window.confirm('Register '+intent.intent+' request for review? No action will execute.')){q('#status').textContent='Cancelled';return}const d=await api('/api/assistant/confirm','POST',{token:intent.confirmation_token,confirmed:true});bubble(prompt,true);bubble('Request #'+d.id+' pending review. No action executed.')}else{const d=await queuedChat(prompt,cid,personality,everydaySkill);bubble(prompt,true,'','Admin → '+personalityLabel(d.personality));bubble(d.response||d.status,false,'',personalityLabel(d.personality));q('#status').textContent='Message: '+d.status}}else{const d=await api('/api/assistant/requests','POST',{conversation_id:cid,kind:mode,instruction:prompt});bubble(prompt,true);bubble('Request #'+d.id+' queued for manual review. No change executed.')}q('#prompt').value='';if(!q('#status').textContent.startsWith('Department:'))q('#status').textContent=''}catch(e){fail(e)}finally{busy=false;q('#send').disabled=false}};q('#requests').onclick=async()=>{if(busy)return;try{const d=await api('/api/assistant/requests');cid=null;closeUpgradeForm();q('#ai-upgrade-drafts').hidden=true;renderCollaboration(false);resetAttachments();q('#messages').replaceChildren();for(const r of d.requests){bubble('#'+r.id+' '+r.kind+' · '+r.status+'\n'+r.instruction);if(r.status==='pending'){for(const action of ['reviewed','rejected']){const b=document.createElement('button');b.textContent=action;b.onclick=async()=>{try{await api('/api/assistant/requests/'+r.id,'PATCH',{action});q('#requests').click()}catch(e){fail(e)}};q('#messages').append(b)}}}}catch(e){fail(e)}};q('#search').oninput=draw;q('#archived').onchange=draw;q('#theme').onclick=()=>{document.body.classList.toggle('light');try{localStorage.setItem('vision-theme',document.body.classList.contains('light')?'light':'dark')}catch(e){}};try{if(localStorage.getItem('vision-theme')==='light')document.body.classList.add('light')}catch(e){}q('#rename').onclick=async()=>{if(busy||!cid)return;const title=window.prompt('New title');if(!title)return;try{await api('/api/conversations/'+cid,'PATCH',{title});await list()}catch(e){fail(e)}};q('#archive').onclick=async()=>{if(busy||!cid)return;const c=conversations.find(x=>x.id===cid);if(!c)return;try{await api('/api/conversations/'+cid,'PATCH',{archived:!c.archived});cid=null;closeUpgradeForm();q('#ai-upgrade-drafts').hidden=true;renderCollaboration(false);resetAttachments();q('#messages').replaceChildren();await list()}catch(e){fail(e)}};q('#cloud').onclick=async()=>{if(busy)return;try{const d=await api('/api/models');cid=null;closeUpgradeForm();q('#ai-upgrade-drafts').hidden=true;renderCollaboration(false);resetAttachments();q('#messages').replaceChildren();bubble('Local model status (not cloud resource monitoring)\n'+JSON.stringify(d,null,2))}catch(e){fail(e)}};list().catch(fail);
function personalityLabel(p){return p==='male'?'Male AI':p==='female'?'Female AI':'Legacy AI'}
async function queuedChat(prompt,conversation,personality,everydaySkill){if(!['male','female'].includes(personality))throw Error('Select Male AI or Female AI');const who=await api('/api/auth/me');const key='vision-pending:'+who.id+':'+conversation;let pending;try{pending=JSON.parse(localStorage.getItem(key)||'null')}catch(e){}if(!pending||typeof pending.client_id!=='string'||pending.prompt!==undefined){pending={client_id:crypto.randomUUID()};localStorage.setItem(key,JSON.stringify(pending))}const {job}=await api('/api/messaging/jobs','POST',{conversation_id:conversation,client_id:pending.client_id,prompt,personality,...(everydaySkill?{everyday_skill:everydaySkill}:{})});return new Promise((resolve,reject)=>{const preview=document.createElement('div');preview.className='bubble';const output=document.createElement('div');const stop=document.createElement('button');stop.textContent='Stop generation';stop.onclick=()=>api('/api/messaging/jobs/'+job.id+'/cancel','POST',{}).catch(fail);const label=document.createElement('strong');label.textContent=personalityLabel(job.personality);preview.append(label,output,stop);q('#messages').append(preview);const stream=new EventSource('/api/messaging/jobs/'+job.id+'/events');const timeout=setTimeout(()=>{stream.close();preview.remove();reject(Error('Message still pending; resend the same text to reconnect.'))},120000);stream.addEventListener('message_status',e=>{const j=JSON.parse(e.data);output.textContent=j.response||'';q('#status').textContent=j.status==='processing'?'AI is typing…':j.status;if(!['queued','processing'].includes(j.status)){clearTimeout(timeout);stream.close();preview.remove();localStorage.removeItem(key);resolve(j)}});stream.onerror=()=>{q('#status').textContent='Reconnecting…'}})}

let syncing=false;setInterval(async()=>{if(busy||syncing||!cid||document.hidden)return;const id=cid,revision=chatRevision;syncing=true;try{const d=await api('/api/conversations/'+id+'/messages');if(busy||cid!==id||revision!==chatRevision)return;const signature=JSON.stringify(d.messages),changed=collabEnabled!==(d.collaboration_enabled===true);renderCollaboration(d.collaboration_enabled);if(signature!==syncSignature||changed){syncSignature=signature;q('#messages').replaceChildren();for(const m of d.messages){renderExchange(m)}}await renderProposals(id);await refreshUpgradeDrafts(id)}catch(e){fail(e)}finally{syncing=false}},5000);let syncSignature='';

// Remove legacy plaintext outbox entries; preserve only opaque identifiers.
try{for(let i=localStorage.length-1;i>=0;i--){const k=localStorage.key(i);if(k&&k.startsWith('vision-pending:')){try{const v=JSON.parse(localStorage.getItem(k));if(!v||typeof v.client_id!=='string'||'prompt' in v)localStorage.removeItem(k)}catch(e){localStorage.removeItem(k)}}}}catch(e){}

function exportLink(d){const link=document.createElement('a');link.href='/api/generated-documents/'+encodeURIComponent(d.id)+'/download';link.download=d.filename;link.textContent='Download '+d.filename;return link}
function renderExchange(m){if(!m.peer_sender)bubble(m.prompt,true,m.created_at,'Admin → '+personalityLabel(m.personality));bubble(m.response,false,m.created_at,m.peer_sender?personalityLabel(m.personality)+' → '+personalityLabel(m.peer_sender):personalityLabel(m.personality));const bar=document.createElement('div');bar.className='exchange-actions';const exportConversation=cid;for(const action of m.peer_sender?['branch','versions']:['edit','regenerate','branch','versions']){const b=document.createElement('button');b.textContent=action==='edit'?'Edit in branch':action;b.onclick=async()=>{if(busy||!cid)return;const source=cid;try{if(action==='versions'){const d=await api('/api/conversations/'+source+'/versions');window.alert(d.versions.map(v=>v.action+' · '+v.conversation_id).join('\n')||'No versions');return}const data={action,request_id:m.request_id};if(action==='edit'){data.prompt=window.prompt('Edit prompt',m.prompt);if(!data.prompt)return}if(!window.confirm('Create a separate conversation? Original history is preserved.'))return;busy=true;const d=await api('/api/conversations/'+source+'/fork','POST',data);await list();busy=false;await openChat(d.id);q('#status').textContent=d.job?'Generation queued; background worker required':'Branch created'}catch(e){fail(e)}finally{busy=false}};bar.append(b)}if(collabEnabled&&!m.peer_sender&&m.status==='ok'&&['male','female'].includes(m.personality)){const review=document.createElement('button');review.textContent='Ask other AI to review';review.onclick=async()=>{const id=cid;if(!id||!collabEnabled)return;try{await api('/api/conversations/'+id+'/collaboration/review','POST',{request_id:m.request_id});if(cid===id)q('#status').textContent='Peer review queued'}catch(e){fail(e)}};bar.append(review)}if(collabEnabled&&m.peer_sender&&m.status==='ok'){const draft=document.createElement('button');draft.type='button';draft.textContent='Prepare update draft';draft.onclick=()=>showUpgradeForm(m);bar.append(draft)}if(m.status==='ok'&&['male','female'].includes(m.personality)){const learn=document.createElement('button');learn.type='button';learn.textContent='Prepare reusable skill';learn.onclick=()=>prepareReusableSkill(m).catch(fail);bar.append(learn)}const exportButton=document.createElement('button');exportButton.textContent='Generate document';exportButton.onclick=async()=>{if(busy||!cid)return;const conversation=cid,format=window.prompt('Format: pdf, docx, xlsx, pptx, txt, csv, json','pdf');if(!['pdf','docx','xlsx','pptx','txt','csv','json'].includes(format))return;const title=window.prompt('Document title','AI Report');if(!title)return;const structured=window.confirm('Use local AI to restructure this response? Cancel selects plain export.');if(!window.confirm('Authorize private document generation?'))return;busy=true;try{const d=await api('/api/generated-documents','POST',{conversation_id:conversation,request_id:m.request_id,format,title,confirmed:true,structured});if(cid!==conversation)return;recentExports.set(d.id,{conversation,request:m.request_id,id:d.id,filename:d.filename});if(recentExports.size>200)recentExports.delete(recentExports.keys().next().value);bar.append(exportLink(d));q('#status').textContent='Generated '+d.filename}catch(e){fail(e)}finally{busy=false}};bar.append(exportButton);for(const d of recentExports.values())if(d.conversation===exportConversation&&d.request===m.request_id)bar.append(exportLink(d));q('#messages').append(bar)}

q('#library').onclick=async()=>{if(busy)return;try{const state=window.prompt('Library state: active, archived, trash','active');if(!state)return;const term=window.prompt('Search title, folder, tags or messages','');if(term===null)return;const d=await api('/api/conversation-library?state='+encodeURIComponent(state)+'&q='+encodeURIComponent(term));q('#chats').replaceChildren();for(const c of d.conversations){const b=document.createElement('button');b.textContent=(c.folder?c.folder+' / ':'')+c.title+' '+c.tags.join(', ');b.onclick=()=>openChat(c.id).catch(fail);q('#chats').append(b)}}catch(e){fail(e)}};
q('#organize').onclick=async()=>{if(busy||!cid)return;try{const folder=window.prompt('Folder name','');if(folder===null)return;const tags=window.prompt('Tags separated by commas','');if(tags===null)return;await api('/api/conversations/'+cid+'/organization','PATCH',{folder,tags:tags.split(',').map(t=>t.trim()).filter(Boolean)});await list()}catch(e){fail(e)}};
q('#trash').onclick=async()=>{if(busy||!cid)return;try{const action=window.prompt('Type trash or restore');if(!['trash','restore'].includes(action))return;await api('/api/conversations/'+cid+'/organization','PATCH',{trash:action==='trash'});cid=null;closeUpgradeForm();q('#ai-upgrade-drafts').hidden=true;renderCollaboration(false);resetAttachments();q('#messages').replaceChildren();await list()}catch(e){fail(e)}};
q('#export').onclick=()=>{if(cid&&!busy)window.location.assign('/api/conversations/'+cid+'/export')};

q('#specialized').onclick=async()=>{if(busy)return;try{const d=await api('/api/specialized-assistants');const action=window.prompt('Choose assistant ID or automatic. Selection applies to newly queued messages.\n'+d.assistants.map(a=>a.id+' — '+(a.enabled&&a.department_enabled?'available':'disabled')).join('\n'),'automatic');if(action===null)return;await api('/api/specialized-assistants/selection','PUT',{id:action==='automatic'?null:action});q('#status').textContent='Assistant preference saved'}catch(e){fail(e)}};

async function renderProposals(id){const d=await api('/api/administration/conversation-proposals/'+id);if(cid!==id)return;const previous=q('#chat-proposals');if(previous)previous.remove();const panel=document.createElement('div');panel.id='chat-proposals';for(const p of d.proposals){const card=document.createElement('div');card.className='bubble';const label=document.createElement('p');label.textContent='AI proposal #'+p.id+' · '+p.status+' · '+p.instruction;card.append(label);if(p.result){const pre=document.createElement('pre');pre.textContent=p.result;card.append(pre)}if(p.status==='pending')for(const decision of ['approved','rejected']){const b=document.createElement('button');b.textContent=decision==='approved'?'Approve diagnostics':'Reject';b.onclick=async()=>{if(cid!==id||busy)return;try{await api('/api/administration/approvals/'+p.id,'PATCH',{status:decision});await renderProposals(id)}catch(e){fail(e)}};card.append(b)}panel.append(card)}q('#messages').append(panel)}

function resetAttachments(){window.visionCamera?.stop();q('#attachment-panel').hidden=true;q('#attachment-cards').replaceChildren();q('#attachment-status').textContent='';q('#attachment-progress').value=0}
function attachmentNode(tag,content){const n=document.createElement(tag);n.textContent=content;return n}
function uploadFile(file,id){return new Promise((resolve,reject)=>{const xhr=new XMLHttpRequest(),data=new FormData(),bar=q('#attachment-progress');data.append('file',file);data.append('conversation_id',id);xhr.upload.addEventListener('progress',e=>{if(cid===id&&e.lengthComputable)bar.value=100*e.loaded/e.total});xhr.open('POST','/api/attachments');xhr.setRequestHeader('X-Vision-Request','1');xhr.timeout=60000;xhr.onload=()=>{if(xhr.status===201){if(cid===id)bar.value=100;resolve()}else reject(Error('Upload rejected: '+xhr.status))};xhr.onerror=xhr.ontimeout=xhr.onabort=()=>reject(Error('Upload interrupted'));xhr.send(data)})}
function inspectionDescription(inspection) {
 const metadata = inspection.metadata;
 if (metadata.text_extraction !== 'tesseract') return '';
 const names = {eng: 'English', ben: 'Bengali'};
 const languages = metadata.ocr_languages.map(code => names[code] || code).join(', ');
 return 'Tesseract OCR · Configured languages: ' + languages
     + (inspection.text.trim() ? ' · Review the extracted text before authorizing analysis.' : ' · No text found.');
}
async function drawAttachments(id){const d=await api('/api/attachments?conversation_id='+encodeURIComponent(id));if(cid!==id)return;const panel=q('#attachment-cards');panel.replaceChildren();const health=attachmentNode('button','Check scanner health');health.type='button';health.onclick=async()=>{if(busy)return;busy=true;try{const d=await api('/api/attachments/scanner-health');if(cid===id)q('#attachment-status').textContent=d.ready?'Scanner ready':'Scanner unavailable'}catch(e){fail(e)}finally{busy=false}};panel.append(health);for(const f of d.attachments){const card=attachmentNode('section','');card.className='attachment-card';card.append(attachmentNode('strong',f.filename),attachmentNode('p',f.size+' bytes · Quarantined · Scan: '+(f.scan_status||'unscanned')));let token=null,reviewed=false;const preview=attachmentNode('pre',''),extraction=attachmentNode('p',''),result=attachmentNode('div',''),question=document.createElement('input');question.placeholder='Ask about this document';question.maxLength=1000;question.setAttribute('aria-label','Document question');const controls=document.createElement('div');controls.className='attachment-actions';const add=(name,fn)=>{const b=attachmentNode('button',name);b.type='button';b.onclick=async()=>{if(cid!==id||busy)return;busy=true;const buttons=[...controls.querySelectorAll('button')];buttons.forEach(x=>x.disabled=true);try{await fn()}catch(e){if(cid===id)q('#attachment-status').textContent=e.message}finally{busy=false;buttons.forEach(x=>x.disabled=false)}};controls.append(b);return b};const url='/api/attachments/'+encodeURIComponent(f.id);add('Scan attachment',async()=>{token=null;reviewed=false;visualButton.hidden=true;preview.textContent='';extraction.textContent='';result.textContent='';q('#attachment-status').textContent='Scanning…';const scan=await api(url+'/scan','POST',{confirmed:true});if(cid===id)q('#attachment-status').textContent='Scan: '+scan.verdict});add('Inspect and preview',async()=>{reviewed=false;token=null;visualButton.hidden=true;preview.textContent='';extraction.textContent='';const d=await api(url+'/inspect','POST',{});if(cid!==id)return;extraction.textContent=inspectionDescription(d.inspection);preview.textContent=d.inspection.text||JSON.stringify(d.inspection.metadata);reviewed=Boolean(d.inspection.text.trim());visualButton.hidden=!d.visual_available});add('Authorize analysis',async()=>{if(!reviewed)throw Error('Inspect and review text first');if(!window.confirm('I reviewed the extracted text and authorize one local AI analysis.'))return;token=(await api(url+'/authorize-analysis','POST',{confirm_reviewed_text:true})).token;q('#attachment-status').textContent='Analysis authorized for five minutes'});add('Revoke authorization',async()=>{await api(url+'/revoke-analysis','POST',{});token=null;q('#attachment-status').textContent='Authorization revoked'});const analyze=async mode=>{if(!token)throw Error('Authorize analysis first');if(mode==='question'&&!question.value.trim())throw Error('Enter a question');const t=token;token=null;result.replaceChildren();const d=await api(url+'/analyze','POST',{token:t,mode,question:mode==='summary'?'':question.value});if(cid!==id)return;result.replaceChildren(attachmentNode('p',d.answer),attachmentNode('small','Source: '+d.source.filename+' · extracted characters '+d.source.offset_start+'–'+d.source.offset_end),attachmentNode('small','SHA-256: '+d.source.sha256))};const visualButton=add('Describe image',async()=>{
 if(!window.confirm('Authorize one local AI analysis of this image? VisionScale sends a resized PNG without file metadata.'))return;
 token=null;
 result.replaceChildren();
 const grant=await api(url+'/authorize-analysis','POST',{confirm_visual_analysis:true});
 const d=await api(url+'/analyze','POST',{token:grant.token,mode:'visual',question:''});
 if(cid!==id)return;
 result.replaceChildren(
  attachmentNode('p',d.answer),
  attachmentNode('small','Source: '+d.source.filename+' · Visual analysis'),
  attachmentNode('small','Normalized PNG SHA-256: '+d.source.normalized_sha256)
 );
});visualButton.hidden=true;
add('Teach from this file',async()=>{
 if(!reviewed)throw Error('Inspect and review the extracted text first');
 const personality=q('#personality-choice').value;
 if(!['male','female'].includes(personality))throw Error('Select the AI for this lesson first');
 const language=window.prompt('Lesson language: en for English, bn for Bengali, hi for Hindi','bn');if(language===null)return;
 const level=window.prompt('Learner level: beginner, intermediate, or advanced','beginner');if(level===null||cid!==id)return;
 if(!['en','bn','hi'].includes(language.trim().toLowerCase())||!['beginner','intermediate','advanced'].includes(level.trim().toLowerCase()))throw Error('Choose one of the listed languages and levels');
 const lesson={personality,language:language.trim().toLowerCase(),level:level.trim().toLowerCase()};
 if(!window.confirm('Allow '+personalityLabel(personality)+' to use only the reviewed text for one '+lesson.level+' lesson?'))return;
 const grant=await api(url+'/authorize-analysis','POST',{confirm_reviewed_text:true,lesson});
 token=null;result.replaceChildren();q('#attachment-status').textContent='Preparing a local lesson…';
 const d=await api(url+'/analyze','POST',{token:grant.token,mode:'lesson',question:question.value,lesson});
 if(cid!==id)return;
 result.replaceChildren(attachmentNode('strong',personalityLabel(personality)+' · Lesson'),attachmentNode('p',d.answer),attachmentNode('small','Source: '+d.source.filename));
 for(const c of d.citations)result.append(attachmentNode('small','Excerpt '+c.id+' · characters '+c.start+'–'+c.end));
 q('#attachment-status').textContent='Lesson saved in this chat.';
});
add('Summarize',()=>analyze('summary'));add('Ask question',()=>analyze('question'));add('Retention',async()=>{const days=window.prompt('Retention days (1–365)','30');if(days===null)return;await api(url,'PATCH',{retention_days:Number(days)});q('#attachment-status').textContent='Retention updated'});add('Delete attachment',async()=>{if(!window.confirm('Delete this attachment?'))return;await api(url,'DELETE');await drawAttachments(id)});card.append(controls,extraction,preview,question,result);panel.append(card)}}
q('#attach').onclick=async()=>{if(busy||!cid){fail(Error('Select a conversation first'));return}busy=true;q('#attachment-file').disabled=true;q('#attachment-panel').hidden=false;try{await drawAttachments(cid);q('#attachment-status').textContent='Ready to upload'}catch(e){fail(e)}finally{busy=false;q('#attachment-file').disabled=false}};
q('#attachment-file').onchange=async()=>{const f=q('#attachment-file').files[0],id=cid;q('#attachment-file').value='';if(!f||!id||busy){if(f)q('#attachment-status').textContent='Workspace busy; select file again';return}busy=true;q('#attachment-file').disabled=true;q('#attachment-progress').value=0;try{q('#attachment-status').textContent='Uploading…';await uploadFile(f,id);if(cid===id){q('#attachment-status').textContent='Upload complete; quarantined';await drawAttachments(id)}}catch(e){if(cid===id)q('#attachment-status').textContent=e.message}finally{busy=false;q('#attachment-file').disabled=false}};

q('#generated-library').onclick=async()=>{if(busy)return;busy=true;try{const d=await api('/api/generated-documents');cid=null;closeUpgradeForm();q('#ai-upgrade-drafts').hidden=true;renderCollaboration(false);resetAttachments();q('#messages').replaceChildren();for(const f of d.documents){const card=document.createElement('section');card.className='bubble';const label=document.createElement('p');label.textContent=f.filename+' · '+f.size+' bytes · expires '+f.expires_at+' UTC';const link=document.createElement('a');link.href='/api/generated-documents/'+encodeURIComponent(f.id)+'/download';link.download=f.filename;link.textContent='Download';const remove=document.createElement('button');remove.textContent='Delete document';remove.onclick=async()=>{if(busy||!window.confirm('Delete generated document?'))return;busy=true;try{await api('/api/generated-documents/'+encodeURIComponent(f.id),'DELETE',{});recentExports.delete(f.id);card.remove()}catch(e){fail(e)}finally{busy=false}};const versions=document.createElement('button');versions.textContent='Version history';versions.onclick=()=>versionWorkspace(f.id,card);card.append(label,link,remove,versions);q('#messages').append(card)}if(!d.documents.length)bubble('No generated documents')}catch(e){fail(e)}finally{busy=false}};

async function versionWorkspace(id,card){
 if(busy)return;busy=true;
 try{
 const base='/api/generated-documents/',url=base+encodeURIComponent(id),d=await api(url+'/versions');
 let panel=card.querySelector('.version-panel');if(!panel){panel=document.createElement('section');panel.className='version-panel';card.append(panel)}panel.replaceChildren();
 const heading=document.createElement('h3');heading.textContent='Document version history';panel.append(heading);
 const action=(label,fn,parent=panel)=>{const btn=document.createElement('button');btn.textContent=label;btn.onclick=async()=>{if(busy)return;busy=true;try{await fn()}catch(e){fail(e)}finally{busy=false}};parent.append(btn)};
 const refresh=async()=>{busy=false;await versionWorkspace(id,card)};
 for(const v of d.history||d.versions){const row=document.createElement('div');row.textContent='Version '+v.version+(v.available===false?' · unavailable':'');panel.append(row);if(v.available===false)continue;
 const target=base+encodeURIComponent(v.id),link=document.createElement('a');link.href=target+'/download';link.textContent='Download version '+v.version;row.append(link);
 action('Restore version '+v.version,async()=>{if(!window.confirm('Restore as a new snapshot?'))return;await api(target+'/restore-version','POST',{confirmed:true});await refresh()},row);
 action('Compare version '+v.version,async()=>{const result=await api(url+'/compare-version','POST',{other_id:v.id});const pre=document.createElement('pre');pre.textContent=result.diff|| (result.identical?'Identical content':'Different content');panel.append(pre)},row);
 }
 const input=document.createElement('textarea');input.setAttribute('aria-label','Revision text');input.maxLength=8000;panel.append(input);
 for(const mode of ['manual','ai'])action(mode==='manual'?'Save manual revision':'Generate AI revision',async()=>{if(!input.value.trim()||!window.confirm('Create a new '+mode+' revision?'))return;await api(url+'/revise','POST',{confirmed:true,mode,text:input.value});await refresh()});
 }catch(e){fail(e)}finally{busy=false}
}

;(() => {
  const toggle = document.getElementById('mobile-nav-toggle');
  const panel = document.getElementById('mobile-nav-panel');
  if (!toggle || !panel) return;
  const mobile = window.matchMedia('(max-width: 650px)');
  function setExpanded(expanded) {
    if (!expanded && panel.contains(document.activeElement)) toggle.focus();
    panel.classList.toggle('nav-collapsed', !expanded);
    toggle.setAttribute('aria-expanded', String(expanded));
  }
  toggle.addEventListener('click', () => setExpanded(toggle.getAttribute('aria-expanded') !== 'true'));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && mobile.matches && toggle.getAttribute('aria-expanded') === 'true' &&
        (panel.contains(document.activeElement) || document.activeElement === toggle)) {
      setExpanded(false);
      toggle.focus();
    }
  });
  function resetDesktop(event) { if (!event.matches) setExpanded(true); }
  if (mobile.addEventListener) mobile.addEventListener('change', resetDesktop);
  else if (mobile.addListener) mobile.addListener(resetDesktop);
})();

q('#ai-collaboration').onchange=async e=>{const id=cid;if(!id){renderCollaboration(false);return}const enabled=e.target.checked;e.target.disabled=true;try{await api('/api/conversations/'+id+'/collaboration','PUT',{enabled});if(cid===id){renderCollaboration(enabled);if(!busy)await openChat(id);q('#status').textContent=enabled?'AI collaboration on':'AI collaboration off'}}catch(err){if(cid===id)renderCollaboration(collabEnabled);fail(err)}};

(() => {
  const field=q('#personality-choice');
  const cards=[...document.querySelectorAll('[data-avatar-profile]')];
  function renderAvatars(){
    for(const card of cards){
      const selected=field.value===card.dataset.avatarProfile;
      card.setAttribute('aria-pressed',String(selected));
      card.querySelector('.ai-avatar-state').textContent=selected?'Selected':'Select assistant';
    }
  }
  for(const card of cards)card.addEventListener('click',()=>{
    if(busy)return;
    field.value=card.dataset.avatarProfile;
    field.dispatchEvent(new Event('change',{bubbles:true}));
  });
  field.addEventListener('change',renderAvatars);
  field.addEventListener('vision-recipient-ready',renderAvatars);
  renderAvatars();
})();

let upgradeSource=null,upgradeDraftSignature='';
const upgradeTitle=target=>({male:'Male AI',female:'Female AI',website:'Private website',admin_dashboard:'Admin dashboard'}[target]||'Update');
function closeUpgradeForm(){upgradeSource=null;q('#ai-upgrade-form').hidden=true;q('#ai-upgrade-limits').value=''}
function showUpgradeForm(message){
 if(!cid||!collabEnabled)return;
 upgradeSource={id:message.request_id,cid};
 const area=q('#ai-upgrade-drafts'),field=q('#ai-upgrade-target');
 area.hidden=false;area.open=true;field.replaceChildren();
 for(const target of [message.peer_sender,'website','admin_dashboard']){
   const item=document.createElement('option');item.value=target;item.textContent=upgradeTitle(target);field.append(item);
 }
 q('#ai-upgrade-form').hidden=false;q('#ai-upgrade-limits').value='';field.focus();
}
async function refreshUpgradeDrafts(id){
 const {drafts}=await api('/api/conversations/'+id+'/upgrade-drafts');
 if(cid!==id)return;
 const list=q('#ai-upgrade-list');
 q('#ai-upgrade-drafts').hidden=!drafts.length&&!upgradeSource;
 const signature=JSON.stringify([id,drafts]);
 if(signature===upgradeDraftSignature)return;
 const expanded=new Set([...list.querySelectorAll('details[open]')].map(item=>item.dataset.draftId));
 upgradeDraftSignature=signature;list.replaceChildren();
 for(const d of drafts){
   const row=document.createElement('li'), detail=document.createElement('details'), title=document.createElement('summary');
   detail.dataset.draftId=d.id;detail.open=expanded.has(d.id);
   title.textContent=upgradeTitle(d.target)+' · Draft only';
   detail.append(title);
   const entries=[['Proposed by',personalityLabel(d.proposer)],['Reviewed by',personalityLabel(d.reviewer)],['Designated implementer',personalityLabel(d.implementer)],['Limits',d.limits||'Existing restrictions; no additional limits entered'],['Proposal excerpt',d.proposal_excerpt],['Peer review excerpt',d.review_excerpt],['Draft fingerprint',d.digest]];
   for(const [label,value] of entries){const p=document.createElement('p');p.style.overflowWrap='anywhere';p.textContent=label+': '+value;detail.append(p)}
   const research=document.createElement('p');research.textContent=d.research?'Research only: '+d.research.status+' · '+d.research.topic:'No research approved';
   detail.append(research);
   function control(label,action){const button=document.createElement('button');button.type='button';button.textContent=label;button.onclick=()=>action().catch(fail);detail.append(button)}
   if(!d.research)control('Approve research only',async()=>{
      const topic=window.prompt('Enter the public search topic. Do not include private information.');if(topic===null)return;
      const input=window.prompt('Allowed domains separated by commas, for example: w3.org, developer.mozilla.org');if(input===null)return;
      const hosts=input.split(',').map(v=>v.trim()).filter(Boolean);
      if(cid!==id||!topic.trim()||!hosts.length)return;
      if(!window.confirm('Approve research only?\n\nPublic search: '+topic.trim()+'\nAllowed sites: '+hosts.join(', ')+'\n\nNo development or deployment will be authorized.'))return;
      await api('/api/conversations/'+id+'/upgrade-drafts/'+d.id+'/research','POST',{digest:d.digest,topic,hosts,confirm:true});
      if(cid===id){await refreshUpgradeDrafts(id);q('#status').textContent='Research queued. No update authorized.'}
   });
   if(d.research&&['queued','running'].includes(d.research.status))control('Stop research',async()=>{
      if(cid!==id||!window.confirm('Stop this research job?'))return;
      await api('/api/research/jobs/'+d.research.job_id+'/stop','POST',{confirm:true});
      if(cid===id)await refreshUpgradeDrafts(id);
   });
   if(d.research?.report_id)control('Read research evidence',async()=>{
      if(cid!==id||!detail.isConnected)return;
      detail.querySelector('.upgrade-research-evidence')?.remove();
      const evidence=document.createElement('div');evidence.className='upgrade-research-evidence';detail.append(evidence);
      await window.visionResearchEvidence.show(d.research.report_id,evidence,api);
   });
   const basePlan='/api/conversations/'+id+'/upgrade-drafts/'+d.id+'/development';
   if(d.research?.status==='completed'&&d.research.report_id)control(d.development?'Revise development plan':'Prepare development plan',async()=>{
      const prior=d.development;
      const changes=window.prompt('Proposed changes',prior?.changes||'');if(changes===null)return;
      const paths=window.prompt('Exact repository-relative file paths, separated by commas',prior?.files.join(', ')||'');if(paths===null)return;
      const tests=window.prompt('Tests and data-preservation checks',prior?.tests||'');if(tests===null)return;
      const rollback=window.prompt('Backup and rollback steps',prior?.rollback||'');if(rollback===null||cid!==id)return;
      await api(basePlan,'POST',{digest:d.digest,files:paths.split(',').map(s=>s.trim()).filter(Boolean),changes,tests,rollback});
      if(cid===id){await refreshUpgradeDrafts(id);q('#status').textContent='Plan saved. No coding authorized.'}
   });
   if(d.development){
      const plan=d.development;
      for(const [label,value] of [['Development plan',plan.status.replaceAll('_',' ')],['Proposed changes',plan.changes],['Exact files',plan.files.join(', ')],['Tests and data checks',plan.tests],['Backup and rollback',plan.rollback],['Plan fingerprint',plan.digest]]){
        const line=document.createElement('p');line.textContent=label+': '+value;detail.append(line);
      }
      if(plan.status==='awaiting_review')control('Approve exact development plan',async()=>{
        if(cid!==id||!window.confirm('Approve this exact plan for private staging only? No code will run and nothing will go live from this approval.'))return;
        await api(basePlan+'/'+plan.id+'/decision','POST',{digest:plan.digest,decision:'approve',confirm:true});
        if(cid===id){await refreshUpgradeDrafts(id);q('#status').textContent='Plan approved for staging. No code was run.'}
      });
      if(['approved_for_staging','expired'].includes(plan.status))control('Revoke development approval',async()=>{
        if(cid!==id||!window.confirm('Revoke this development approval?'))return;
        await api(basePlan+'/'+plan.id+'/decision','POST',{digest:plan.digest,decision:'revoke',confirm:true});
        if(cid===id){await refreshUpgradeDrafts(id);q('#status').textContent='Development approval revoked.'}
      });
   }
   row.append(detail);list.append(row);
 }
}
q('#ai-upgrade-cancel').onclick=()=>{const id=cid;closeUpgradeForm();if(id)refreshUpgradeDrafts(id).catch(fail)};
q('#ai-upgrade-form').onsubmit=async event=>{
 event.preventDefault();
 const source=upgradeSource;
 if(!source||cid!==source.cid||!collabEnabled)return;
 const target=q('#ai-upgrade-target').value,limits=q('#ai-upgrade-limits').value;
 try{await api('/api/conversations/'+source.cid+'/upgrade-drafts','POST',{request_id:source.id,target,limits});
  if(cid===source.cid){closeUpgradeForm();await refreshUpgradeDrafts(source.cid);q('#status').textContent='Draft saved. No work authorized.'}
 }catch(e){fail(e)}
};

window.visionCameraBridge=Object.freeze({
 currentConversation:()=>cid,
 async attach(file,id){
   if(!id||cid!==id||busy)throw Error('Select this conversation and wait until it is ready.');
   busy=true;q('#attachment-file').disabled=true;q('#attachment-panel').hidden=false;q('#attachment-progress').value=0;
   try{q('#attachment-status').textContent='Uploading photo…';await uploadFile(file,id);q('#attachment-status').textContent='Photo attached; waiting for safety checks.';await drawAttachments(id)}
   finally{busy=false;q('#attachment-file').disabled=false}
 }
});

(() => {
  const chooser=q('#everyday-skill'),hint=q('#everyday-skill-hint'),mode=q('#mode');
  const skills=new Map();
  function update(){
    chooser.disabled=mode.value!=='chat';
    const item=skills.get(chooser.value);
    hint.textContent=!chooser.disabled&&item?item.hint+' · Advisory text only.':'';
  }
  chooser.addEventListener('change',update);mode.addEventListener('change',update);
  async function refresh(){
    try{
      const {skills:items}=await api('/api/ai/everyday-skills');
      const selected=chooser.value;
      chooser.replaceChildren(new Option('General chat',''));skills.clear();
      for(const item of items){skills.set(item.id,item);chooser.add(new Option(item.name,item.id))}
      chooser.value=skills.has(selected)?selected:'';update();
    }catch{hint.textContent='Skill list unavailable. General chat still works.'}
  }
  window.visionEverydaySkillsRefresh=refresh;
  refresh();
})();

window.visionEvidenceChat=Object.freeze({
 prepare(text){
  if(!cid||busy)return 'Open a conversation before preparing an AI comparison.';
  const composer=q('#prompt'),chooser=q('#everyday-skill');
  if(![...chooser.options].some(o=>o.value==='research-evidence'))return 'The evidence review skill is unavailable.';
  if(composer.value.trim())return 'Your composer has an unsent draft. Send or clear it before adding evidence.';
  q('#mode').value='chat';q('#mode').dispatchEvent(new Event('change'));
  chooser.value='research-evidence';chooser.dispatchEvent(new Event('change'));
  composer.value=text;composer.dispatchEvent(new Event('input',{bubbles:true}));composer.focus();
  return 'Evidence draft ready. Select an AI and review before sending.';
 }
});

async function prepareReusableSkill(message){
 const chat=cid;
 if(!chat||busy)return;
 const name=window.prompt('Name for these reusable steps');if(name===null)return;
 const steps=window.prompt('Review and edit the steps to keep. Remove private or one-off details.',message.response.slice(0,1600));if(steps===null)return;
 const worked=window.prompt('What worked or how did you check the result?');if(worked===null||cid!==chat)return;
 await api('/api/ai/reusable-skills','POST',{cid:chat,source:message.request_id,name,steps,worked});
 q('#reusable-skills').open=true;await refreshReusableSkills();q('#status').textContent='Reusable skill saved as a draft. Not approved.';
}
async function refreshReusableSkills(){
 const {skills}=await api('/api/ai/reusable-skills');
 const list=q('#reusable-skill-records');list.replaceChildren();
 for(const recipe of skills){
  const row=document.createElement('li'),detail=document.createElement('details'),head=document.createElement('summary');
  head.textContent=recipe.name+' · '+recipe.status;detail.append(head);
  for(const [label,value] of [['From',personalityLabel(recipe.profile)],['Steps',recipe.steps],['What worked',recipe.worked]]){
   const field=document.createElement('p');field.textContent=label+': '+value;detail.append(field);
  }
  if(recipe.status==='draft'||recipe.status==='approved'){
   const approve=recipe.status==='draft',control=document.createElement('button');
   control.type='button';control.textContent=approve?'Approve reusable steps':'Revoke reusable skill';
   control.onclick=async()=>{
    if(!window.confirm(approve?'Approve these exact steps for either AI to use as text guidance only?':'Stop this skill and withdraw approval? Saved chat history stays.'))return;
    try{await api('/api/ai/reusable-skills/'+recipe.id+'/decision','POST',{digest:recipe.digest,decision:approve?'approve':'revoke',confirm:true});
       await Promise.all([refreshReusableSkills(),window.visionEverydaySkillsRefresh()]);q('#status').textContent=approve?'Approved for both AIs.':'Reusable skill approval revoked.';
    }catch(error){fail(error)}
   };
   detail.append(control);
  }
  row.append(detail);list.append(row);
 }
}
q('#reusable-skills').addEventListener('toggle',()=>{if(q('#reusable-skills').open)refreshReusableSkills().catch(fail)});

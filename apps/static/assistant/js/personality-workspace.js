"use strict";
(() => {
 const el=id=>document.getElementById("personality-"+id);
 const base="/api/ai/personality-workspace";
 let editing=null, busy=false, refreshing=false;
 async function api(path="",method="GET",body){
  const response=await fetch(base+path,{method,credentials:"same-origin",cache:"no-store",headers:{"Content-Type":"application/json","X-Vision-Request":"1"},...(body===undefined?{}:{body:JSON.stringify(body)})});
  const data=await response.json(); if(!response.ok)throw Error(data.error||"Request failed"); return data;
 }
 function status(message){el("status").textContent=message}
 function handle(fn){return async()=>{try{await fn()}catch(error){status(error.message)}}}
 function button(label,fn){const b=document.createElement("button"); b.type="button";b.textContent=label;b.addEventListener("click",handle(fn));return b}
 async function refresh(){
  if(refreshing)return;
  refreshing=true;
  try {
   const d=await api();
   el("choice").value=d.selected||"";
   el("retention").value=String(d.retention);
   el("history").textContent=(d.context?.history||[]).map(([p,r])=>"Admin: "+p+"\nAI: "+r).join("\n\n");
   el("notes").replaceChildren();
   for(const n of d.notes){
    const row=document.createElement("li"), text=document.createElement("p");
    text.textContent=n.scope+": "+n.body;row.append(text);
    row.append(button("Edit",async()=>{editing=n.id;el("note-scope").value=n.scope;el("note-body").value=n.body;el("note-save").textContent="Update note"}));
    row.append(button("Delete",async()=>{if(!confirm("Delete this memory note?"))return;await api("/notes/"+n.id,"DELETE",{confirmed:true});if(editing===n.id){editing=null;el("note-body").value="";el("note-save").textContent="Save note"}await refresh()}));
    el("notes").append(row);
   }
   status(d.enabled?"Local AI enabled":"Enable conversation assistance in Admin controls.");
  } finally {refreshing=false}
 }
 el("refresh").addEventListener("click",handle(refresh));
 el("choice").addEventListener("change",handle(async()=>{const p=el("choice").value;if(!p){await refresh();return}await api("/selection","PUT",{personality:p});el("reply").textContent="";await refresh()}));
 el("note-save").addEventListener("click",handle(async()=>{const data={scope:el("note-scope").value,body:el("note-body").value};if(editing===null)await api("/notes","POST",data);else await api("/notes/"+editing,"PATCH",data);editing=null;el("note-body").value="";el("note-save").textContent="Save note";await refresh()}));
 el("retention-save").addEventListener("click",handle(async()=>{if(!confirm("Apply retention and remove expired chat history?"))return;await api("/retention","PUT",{months:Number(el("retention").value),confirmed:true});await refresh()}));
 el("clear").addEventListener("click",handle(async()=>{if(!el("choice").value||!confirm("Permanently clear selected AI chat history?"))return;await api("/clear","POST",{personality:el("choice").value,confirmed:true});await refresh()}));
 el("stop").addEventListener("click",handle(async()=>{await api("/cancel","POST",{});status("Cancellation requested")}));
 el("send").addEventListener("click",handle(async()=>{
  if(busy)return;
  const p=el("choice").value,prompt=el("prompt").value;
  if(!p||!prompt.trim())throw Error("Select AI and enter a message");
  busy=true;el("send").disabled=true;el("choice").disabled=true;el("reply").textContent="";
  let reader=null;
  try{
   const res=await fetch(base+"/chat?stream=1",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json","X-Vision-Request":"1"},body:JSON.stringify({personality:p,prompt})});
   if(!res.ok||!res.body)throw Error("Streaming unavailable");
   reader=res.body.getReader();const decoder=new TextDecoder();let buffer="",done=false;
   for(;;){
    const part=await reader.read();if(part.done)break;
    buffer+=decoder.decode(part.value,{stream:true});if(buffer.length>1000000)throw Error("Stream limit exceeded");
    const lines=buffer.split("\n");buffer=lines.pop();
    for(const line of lines){if(!line)continue;const event=JSON.parse(line);
     if(event.type==="delta"&&!done)el("reply").textContent+=event.text;
     else if(event.type==="error")throw Error(event.message);
     else if(event.type==="done"&&event.personality===p)done=true;
    }
   }
   if(!done)throw Error("Reply interrupted; not confirmed saved");
   el("prompt").value="";await refresh();
  } finally {if(reader)await reader.cancel().catch(()=>{});busy=false;el("send").disabled=false;el("choice").disabled=false}
 }));
 handle(refresh)();
})();

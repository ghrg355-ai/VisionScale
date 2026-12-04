"use strict";
(() => {
 const el=id=>document.getElementById("personality-"+id),base="/api/ai/personality-workspace";
 let editing=null;
 async function api(path="",method="GET",body){
  const response=await fetch(base+path,{method,credentials:"same-origin",cache:"no-store",headers:{"Content-Type":"application/json","X-Vision-Request":"1"},...(body===undefined?{}:{body:JSON.stringify(body)})});
  const data=await response.json();if(!response.ok)throw Error(data.error||"Request failed");return data;
 }
 function status(message){el("status").textContent=message}
 function handle(fn){return async()=>{try{await fn()}catch(error){status(error.message)}}}
 function button(label,fn){const b=document.createElement("button");b.type="button";b.textContent=label;b.addEventListener("click",handle(fn));return b}
 async function refresh(){
  const d=await api();el("notes").replaceChildren();
  for(const n of d.notes){const row=document.createElement("li"),text=document.createElement("p");text.textContent=n.scope+": "+n.body;row.append(text);
   row.append(button("Edit",async()=>{editing=n.id;el("note-scope").value=n.scope;el("note-body").value=n.body;el("note-save").textContent="Update note"}));
   row.append(button("Delete",async()=>{if(!confirm("Delete this memory note?"))return;await api("/notes/"+n.id,"DELETE",{confirmed:true});if(editing===n.id){editing=null;el("note-body").value="";el("note-save").textContent="Save note"}await refresh()}));
   el("notes").append(row);
  }
  status(d.enabled?"Conversation assistance enabled":"Enable conversation assistance in Admin controls.");
 }
 el("refresh").addEventListener("click",handle(refresh));
 el("choice").addEventListener("change",handle(async()=>{const p=el("choice").value;if(p)await api("/selection","PUT",{personality:p})}));
 el("note-save").addEventListener("click",handle(async()=>{const data={scope:el("note-scope").value,body:el("note-body").value};if(editing===null)await api("/notes","POST",data);else await api("/notes/"+editing,"PATCH",data);editing=null;el("note-body").value="";el("note-save").textContent="Save note";await refresh()}));
 handle(async()=>{const d=await api();if(!el("choice").value)el("choice").value=d.selected||"";el("choice").dispatchEvent(new Event("vision-recipient-ready"));await refresh()})();
})();

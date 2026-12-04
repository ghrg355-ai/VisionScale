(() => {
  "use strict";
  const message=document.getElementById("research-message");
  const preview=document.getElementById("research-preview");
  const confirm=document.getElementById("research-confirm");
  const refresh=document.getElementById("research-refresh");
  const output=document.getElementById("research-result");
  if (![message, preview, confirm, refresh, output].every(Boolean)) return;
  let approvedText=null, job=null, busy=false;
  async function call(url,body) {
    const options={credentials:"same-origin",cache:"no-store",redirect:"error"};
    if(body!==undefined) Object.assign(options,{method:"POST",headers:{"Content-Type":"application/json","X-Vision-Request":"1"},body:JSON.stringify(body)});
    const response=await fetch(url,options);
    if(!response.ok) throw new Error("Request unavailable");
    return response.json();
  }
  async function execute(action) {
    if(busy) return;
    busy=true; preview.disabled=true; confirm.disabled=true; refresh.disabled=true;
    try { await action(); } catch (_) { output.textContent="Research request unavailable."; }
    finally { busy=false; preview.disabled=false; confirm.disabled=approvedText===null||approvedText!==message.value; refresh.disabled=!job; }
  }
  message.addEventListener("input",()=>{approvedText=null;confirm.disabled=true;});
  preview.addEventListener("click",()=>execute(async()=>{
    approvedText=null;
    const text=message.value;
    const result=await call("/api/research/command",{message:text});
    if(message.value===text && result.status==="confirmation_required") approvedText=text;
    output.textContent=JSON.stringify(result,null,2);
  }));
  confirm.addEventListener("click",()=>execute(async()=>{
    if(approvedText===null||approvedText!==message.value) return;
    const text=approvedText; approvedText=null;
    const result=await call("/api/research/command",{message:text,confirm:true});
    job=result.status==="queued"?result.id:null;
    document.getElementById("research-job-evidence")?.remove();
    output.textContent=JSON.stringify(result,null,2);
  }));
  refresh.addEventListener("click",()=>execute(async()=>{
    if(!job) return;
    const result=await call("/api/research/jobs/"+encodeURIComponent(job));
    output.textContent=JSON.stringify(result,null,2);
    document.getElementById("research-job-evidence")?.remove();
    if(result.status==="completed"&&result.draft_id){
      const area=document.createElement("div");area.id="research-job-evidence";output.after(area);
      await window.visionResearchEvidence.show(result.draft_id,area,call);
    }
  }));
})();

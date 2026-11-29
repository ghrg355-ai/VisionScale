(() => {
  "use strict";
  const el=id=>document.getElementById("research-history-"+id);
  const [status,load,message,list]=["status","load","message","list"].map(el);
  if (![status,load,message,list].every(Boolean)) return;
  let busy=false;
  async function call(url,body) {
    const options={credentials:"same-origin",cache:"no-store",redirect:"error"};
    if(body) Object.assign(options,{method:"POST",headers:{"Content-Type":"application/json","X-Vision-Request":"1"},body:JSON.stringify(body)});
    const r=await fetch(url,options);
    if(!r.ok) throw new Error("Request unavailable");
    return r.json();
  }
  async function refresh() {
    const data=await call("/api/research/jobs?limit=25"+(status.value?"&status="+encodeURIComponent(status.value):""));
    list.replaceChildren();
    for(const job of data.jobs) {
      const li=document.createElement("li");
      li.textContent=job.topic+" — "+job.status+" — "+job.updated_at+" UTC";
      if(["queued","running"].includes(job.status)) {
        const stop=document.createElement("button");
        stop.type="button";stop.textContent="Stop";
        stop.addEventListener("click",()=>execute(async()=>{
          if(!window.confirm("Stop this research task? In-flight retrieval may finish but its results will be discarded.")) return;
          await call("/api/research/jobs/"+encodeURIComponent(job.id)+"/stop",{confirm:true});
          await refresh();
        }));
        li.appendChild(stop);
      }
      list.appendChild(li);
    }
    message.textContent=data.jobs.length+" recent tasks";
  }
  async function execute(action) {
    if(busy) return;
    busy=true;load.disabled=true;status.disabled=true;
    try {await action();} catch (_) {message.textContent="Research tasks unavailable.";list.replaceChildren();}
    finally {busy=false;load.disabled=false;status.disabled=false;}
  }
  load.addEventListener("click",()=>execute(refresh));
  status.addEventListener("change",()=>execute(refresh));
})();

(() => {
  "use strict";
  const el = id => document.getElementById("skill-review-"+id);
  const pid=el("pid"), tid=el("tid"), info=el("info"), submit=el("submit"), load=el("load");
  if (![pid, tid, info, submit, load, el("decision"), el("note"), el("scope")].every(Boolean)) return;
  let inspected=null, busy=false;
  function reset() { inspected=null; submit.disabled=true; }
  pid.addEventListener("input",reset); tid.addEventListener("input",reset);
  async function call(path, data) {
    const opts={credentials:"same-origin",cache:"no-store",redirect:"error"};
    if(data!==undefined) Object.assign(opts,{method:"POST",headers:{"Content-Type":"application/json","X-Vision-Request":"1"},body:JSON.stringify(data)});
    const r=await fetch(path,opts);
    if(!r.ok) throw new Error("Review request unavailable");
    return r.json();
  }
  async function action(fn) {
    if(busy) return;
    busy=true; load.disabled=true; submit.disabled=true;
    try { await fn(); } catch (_) { reset(); info.textContent="Review request unavailable. Inspect again."; }
    finally { busy=false; load.disabled=false; submit.disabled=!inspected; }
  }
  load.addEventListener("click",()=>action(async()=>{
    reset();
    const p=pid.value.trim(), t=tid.value.trim();
    if(!p) throw new Error("Proposal required");
    const root="/api/research/skill-proposals/"+encodeURIComponent(p);
    const proposal=await call(root);
    const history=await call(root+"/reviews");
    const test=t?await call("/api/research/skill-tests/"+encodeURIComponent(t)):null;
    if(pid.value.trim()!==p||tid.value.trim()!==t) return;
    if(test&&(test.report.proposal_id!==p||test.report.proposal_sha256!==proposal.sha256)) throw new Error("Mismatched test");
    inspected={p,t,root,proposal,test};
    info.textContent=JSON.stringify({proposal,test,history},null,2);
  }));
  submit.addEventListener("click",()=>action(async()=>{
    const current=inspected;
    if(!current||current.p!==pid.value.trim()||current.t!==tid.value.trim()) return;
    const decision=el("decision").value, note=el("note").value.trim();
    if(!note) { info.textContent="A review note is required."; return; }
    const data={confirm:true,decision,note,proposal_sha256:current.proposal.sha256};
    if(decision==="approved") {
      if(!current.test||!el("scope").checked) { info.textContent="Inspect a test and acknowledge restricted scope first."; return; }
      Object.assign(data,{test_run_id:current.t,test_report_sha256:current.test.report_sha256,
        artifact_sha256:current.test.report.artifact_sha256,acknowledge_scope:true});
    }
    if(!window.confirm("Record this decision? This will not install a skill.")) return;
    reset();
    const result=await call(current.root+"/reviews",data);
    info.textContent=JSON.stringify(result,null,2);
  }));
})();

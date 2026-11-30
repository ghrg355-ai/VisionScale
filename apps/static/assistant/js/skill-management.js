(() => {
  "use strict";
  const el=id=>document.getElementById("skill-management-"+id);
  const operations=["strip","casefold","normalize_nfc","collapse_whitespace"];
  const actions=["inventory","install","enable","disable","load","save","run"];
  const required=[...actions,...operations,"proposal","review","id","name","max-input","max-output","value","result"];
  if(!required.every(id=>el(id))) return;
  let inspected=null,busy=false;
  const root="/api/research/";
  const show=value=>{el("result").textContent=typeof value==="string"?value:JSON.stringify(value,null,2);};
  function reset(){inspected=null;el("save").disabled=true;}
  function controls(){for(const id of actions) el(id).disabled=busy||(id==="save"&&!inspected);}
  el("name").addEventListener("input",reset);
  function identifier(id,max=128){
    const value=el(id).value.trim();
    if(!value||value.length>max) throw new Error("Invalid identifier");
    return value;
  }
  function integer(id,min,max){
    const raw=el(id).value.trim(),n=Number(raw);
    if(!/^[0-9]+$/.test(raw)||!Number.isSafeInteger(n)||n<min||n>max) throw new Error("Invalid number");
    return n;
  }
  async function call(path,method="GET",data){
    const options={method,credentials:"same-origin",cache:"no-store",redirect:"error"};
    if(method!=="GET") Object.assign(options,{headers:{"Content-Type":"application/json","X-Vision-Request":"1"},body:JSON.stringify(data)});
    const response=await fetch(root+path,options);
    if(!response.ok) throw new Error("Skill request unavailable");
    return response.json();
  }
  async function action(fn){
    if(busy)return;
    busy=true;controls();
    try{await fn();}
    catch(_){reset();show("Skill request unavailable or invalid. Refresh and inspect before trying again.");}
    finally{busy=false;controls();}
  }
  const bind=(id,fn)=>el(id).addEventListener("click",()=>action(fn));
  const confirm=message=>window.confirm(message);
  bind("inventory",async()=>show(await call("skill-installations")));
  bind("install",async()=>{
    const proposal_id=identifier("proposal"),review_id=integer("review",1,Number.MAX_SAFE_INTEGER);
    if(!confirm("Install this exact approved skill in disabled state?"))return;
    const result=await call("skill-installations","POST",{confirm:true,proposal_id,review_id});
    if(typeof result.id==="string")el("id").value=result.id;
    show(result);
  });
  for(const [actionId,enabled] of [["enable",true],["disable",false]]){
    bind(actionId,async()=>{
      const id=identifier("id");
      if(!confirm(enabled?"Enable this approved installation?":"Disable this installation?"))return;
      show(await call("skill-installations/"+encodeURIComponent(id),"PATCH",{confirm:true,enabled}));
    });
  }
  bind("load",async()=>{
    reset();
    const name=identifier("name",80),path="skill-policies/"+encodeURIComponent(name);
    const current=await call(path),history=await call(path+"/history");
    if(el("name").value.trim()!==name)return;
    if(!Number.isSafeInteger(current.revision)||current.revision<0||!current.policy||!Array.isArray(current.policy.operations))throw new Error("Invalid policy");
    for(const op of operations)el(op).checked=current.policy.operations.includes(op);
    el("max-input").value=String(current.policy.max_input);
    el("max-output").value=String(current.policy.max_output);
    inspected={name,path,revision:current.revision};
    show({current,history});
  });
  bind("save",async()=>{
    const current=inspected;
    if(!current||identifier("name",80)!==current.name)return;
    const allowed=operations.filter(op=>el(op).checked);
    if(!allowed.length)throw new Error("Select at least one operation");
    const policy={operations:allowed,max_input:integer("max-input",1,4096),max_output:integer("max-output",1,16384)};
    if(!confirm("Save this policy and disable affected installations until explicitly re-enabled?"))return;
    reset();
    show(await call(current.path,"PATCH",{confirm:true,expected_revision:current.revision,policy}));
  });
  bind("run",async()=>{
    const id=identifier("id"),input=el("value").value;
    if(input.length>4096)throw new Error("Input too long");
    if(!confirm("Execute the currently enabled and approved restricted skill?"))return;
    show(await call("skill-installations/"+encodeURIComponent(id)+"/run","POST",{confirm:true,input}));
  });
})();

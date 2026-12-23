import { useState, useEffect, useRef } from "react";
import { defineFacet } from "@earendil-works/pi-roam/v1";
import { useHeld, useAction, type EntryRecord } from "@earendil-works/pi-roam/v1/web";
import { INPUT_ENTRY, inputAuthor, saidParts } from "@earendil-works/pi-roam/v1/harness";
import { AgentConversation } from "@earendil-works/pi-roam/v1/sessions";
import { SessionParts, type SessionPartProps } from "@earendil-works/pi-roam/v1/web/transcript";
import { radarPlugin } from "./plugin.ts";

type Finding = {id:string;title:string;source_type:string;source:Record<string,unknown>;passage:{text:string};evidence:string;relationship:string;limitations:string;measurements:{lexical_jaccard:number};state:{disposition:string};attached:boolean};
type Snapshot = {profiles:{id:string;name:string}[];snapshot:{context_revision:number;context_profile:{id:string;name:string;root:string;repositories:string[];providers:{history:boolean;git:boolean};collapsed_by_default:boolean}|null;session_context:{task:string};conversation_revision:number;status:string;findings:Finding[]};artifact_ref:{artifact_id:string};categories:Record<string,{label:string;color:string}>;attachments:{id:string;text:string;source:Record<string,unknown>;warning:string}[]};

export default defineFacet((_host,self)=>{
  self.contribute(SessionParts,[{slot:"header",part:radarPlugin.id("indicator"),component:RadarHeader}]);
});
function RadarHeader(props:SessionPartProps){
  return <RadarConversation key={JSON.stringify([props.session,props.conversation])} {...props}/>;
}
function RadarConversation({session,conversation}:SessionPartProps){
  const [token,setToken]=useState("");
  const [expanded,setExpanded]=useState(false);
  const [data,setData]=useState<Snapshot>();
  const [error,setError]=useState("");
  const [selected,setSelected]=useState<string>();
  const [busy,setBusy]=useState(false);
  const [profileDraft,setProfileDraft]=useState("");
  const [taskDraft,setTaskDraft]=useState("");
  const hold=useHeld(AgentConversation,token?{session,conversation}:undefined,[]);
  const owned=hold.kind==="ready"?hold.held:undefined;
  const reader=owned?.can.read;
  const action=useAction(owned);
  const latest=useRef(0);
  const inFlight=useRef(false);
  const current=useRef("");
  const key={session:String(session),conversation:String(conversation)};
  async function send(path:string,body:Record<string,unknown>={},signal?:AbortSignal):Promise<Snapshot>{
    const r=await fetch("http://127.0.0.1:8796/bridge/"+path,{method:"POST",credentials:"omit",headers:{"Content-Type":"application/json","Authorization":"Bearer "+token},body:JSON.stringify({...key,...body}),signal,cache:"no-store"});
    if(!r.ok){const body=await r.json().catch(()=>({}));throw Error(body.error||"Radar bridge rejected the request ("+r.status+").");}
    return await r.json() as Snapshot;
  }
  useEffect(()=>{
    if(!token||!reader)return;
    const controller=new AbortController();
    let stopped=false;
    const tick=async()=>{
      if(inFlight.current||stopped)return;
      inFlight.current=true;
      try{
        const result=await action.overlap(ctx=>reader.entries({limit:40,order:"descending"},ctx));
        if(stopped)return;
        if(result.kind!=="done")throw Error("Roam conversation read unavailable.");
        const entries=(result.value.items as EntryRecord[]).filter(e=>e.kind==="pi.user"||(e.kind===INPUT_ENTRY&&inputAuthor(e)?.kind==="person")).sort((a,b)=>Number(b.id)-Number(a.id));
        const entry=entries[0];
        let value:Snapshot;
        if(entry&&Number(entry.id)>latest.current&&entry.model?.[0]?.role==="user"){
          const content=entry.model[0].content;
          const said=entry.kind===INPUT_ENTRY?(Array.isArray(content)?saidParts(content,entry):undefined):content;
          const text=typeof said==="string"?said:Array.isArray(said)?said.flatMap(p=>p.type==="text"?[p.text]:[]).join("\n\n"):"";
          if(text.trim()){
            value=await send("observe",{entry_id:Number(entry.id),text:text.slice(0,4000)},controller.signal);
            latest.current=Number(entry.id);
          }else value=await send("state",{},controller.signal);
        }else value=await send("state",{},controller.signal);
        if(!stopped){setData(value);setError("");}
      }catch(e){if(!stopped)setError(e instanceof Error?e.message:"Radar unavailable.");}
      finally{inFlight.current=false;}
    };
    void tick(); const timer=setInterval(()=>void tick(),2500);
    return ()=>{stopped=true;controller.abort();clearInterval(timer);};
  },[token,reader,action.overlap,session,conversation]);
  async function change(f:Finding,kind:string){
    if(!data||busy||inFlight.current)return;
    setBusy(true);inFlight.current=true;
    try{
      const next=await send("action",{revision:data.snapshot.conversation_revision,artifact_id:data.artifact_ref.artifact_id,finding_id:f.id,action:kind});
      if(current.current===token)setData(next);
    }catch(e){setError(e instanceof Error?e.message:"Radar action failed.");}
    finally{setBusy(false);inFlight.current=false;}
  }
  useEffect(()=>{
    const p=data?.snapshot.context_profile;
    if(p){setProfileDraft(p.id);setTaskDraft(data?.snapshot.session_context?.task??"");setSelected(undefined);setExpanded(!p.collapsed_by_default);}
  },[data?.snapshot.context_revision,data?.snapshot.context_profile?.id]);
  async function applyContext(){
    if(!data||busy||inFlight.current){setError("Radar is updating; try again in a moment.");return;}
    if(data.attachments.length&&!window.confirm("Changing context clears staged evidence. Continue?"))return;
    setBusy(true);inFlight.current=true;
    try{
      const next=await send("profile",{profile_id:profileDraft,task:taskDraft,context_revision:data.snapshot.context_revision});
      if(current.current===token){setData(next);setSelected(undefined);setError("");if(next.snapshot.context_profile?.collapsed_by_default)setExpanded(false);}
    }catch(e){setError(e instanceof Error?e.message:"Context change failed.");}
    finally{setBusy(false);inFlight.current=false;}
  }
  const findings=data?.snapshot.findings.filter(f=>f.state.disposition!=="dismiss")??[];
  const active=findings.find(f=>f.id===selected);
  function circle(size:number){
    return <svg width={size} height={size} viewBox="0 0 100 100" aria-label="Radar candidate field">
      <circle cx="50" cy="50" r="48" fill="#101d2e" stroke="#5486b2"/>
      {[12,24,36,44].map(r=><circle key={r} cx="50" cy="50" r={r} fill="none" stroke="#395674" strokeWidth=".6"/>)}
      <circle cx="50" cy="50" r="3" fill="#91d2ff"/>
      {findings.map(f=>{const a=parseInt(f.id.slice(0,8),16)/0xffffffff*Math.PI*2-Math.PI/2;const r=42*(.88-.62*f.measurements.lexical_jaccard);return <circle key={f.id} cx={50+r*Math.cos(a)} cy={50+r*Math.sin(a)} r="3" fill={data?.categories[f.source_type]?.color??"#fff"}><title>{f.title}</title></circle>})}
    </svg>;
  }
  return <div style={{position:"relative",display:"inline-flex",alignItems:"center"}}>
    {!token?<button type="button" onClick={()=>{const entered=window.prompt("Enable Radar for this conversation only? The latest committed user prompt and future user prompts (up to 4,000 characters) will be sent to local Radar. No automatic AI injection. Enter the private Radar bridge token:");if(entered){current.current=entered;setToken(entered);latest.current=0;setError("");}}}>Radar off</button>:
    <button type="button" title={error||data?.snapshot.context_profile?.name||"Expand Cognitive Radar"} aria-expanded={expanded} onClick={()=>setExpanded(!expanded)}>{circle(44)}{data?.snapshot.context_profile&&<span>{data.snapshot.context_profile.name}</span>}</button>}
    {token&&expanded&&<section style={{position:"absolute",top:"100%",right:0,zIndex:1000,width:"min(430px,85vw)",maxHeight:"70vh",overflow:"auto",background:"#142236",color:"#e5efff",border:"1px solid #536e90",borderRadius:12,padding:12,boxShadow:"0 6px 25px #0008"}}>
      <div style={{display:"flex",justifyContent:"space-between"}}><strong>Cognitive Radar</strong><button onClick={()=>{current.current="";setToken("");setData(undefined);setExpanded(false);setSelected(undefined);}}>Disable</button></div>
      {!!data?.profiles?.length&&<div style={{display:"grid",gap:6,margin:"10px 0"}}>
        <label>Context profile <select value={profileDraft} onChange={e=>setProfileDraft(e.target.value)}>{data.profiles.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
        <label>Session task <input value={taskDraft} maxLength={1000} placeholder="Today's objective" onChange={e=>setTaskDraft(e.target.value)}/></label>
        <button disabled={busy} onClick={()=>void applyContext()}>Apply context</button>
        <small>{data.snapshot.context_profile?.root} · {data.snapshot.context_profile?.providers.history?"History enabled":"History disabled"} · {data.snapshot.context_profile?.providers.git?data.snapshot.context_profile.repositories.join(", "):"Git disabled"}</small>
      </div>}
      <p>{error||data?.snapshot.status||"Connecting…"} · candidate relationships, not verified usefulness</p>
      <div style={{textAlign:"center"}}>{circle(180)}</div>
      {findings.map(f=><button key={f.id} type="button" style={{display:"block",textAlign:"left",width:"100%",margin:"6px 0",color:data?.categories[f.source_type]?.color}} onClick={()=>{setSelected(f.id);void change(f,"inspect")}}>{f.title}</button>)}
      {active&&<div><p>{active.relationship}</p><pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{active.passage.text}</pre><details><summary>Source and limitations</summary><pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{JSON.stringify(active.source,null,2)}</pre><pre style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{active.evidence}</pre><p>{active.limitations}</p></details>
        <button disabled={busy} onClick={()=>void change(active,active.attached?"remove":"attach")}>{active.attached?"Remove from context":"Stage verified source"}</button>
        {["useful","redundant","incorrect","dismiss"].map(a=><button key={a} disabled={busy} onClick={()=>void change(active,a)}>{a}</button>)}
      </div>}
      {!!data?.attachments.length&&<button onClick={()=>{void navigator.clipboard.writeText(data.attachments.map(a=>JSON.stringify({warning:a.warning,source:a.source,evidence:a.text},null,2)).join("\n\n")).then(()=>setError("Copied. Paste into Roam explicitly if you choose."),()=>setError("Clipboard unavailable; copy the evidence manually."));}}>Copy staged evidence for explicit paste</button>}
    </section>}
  </div>;
}

import { useState } from "react";
import { request } from "../lib/http.js";
import { Send, Bot } from "lucide-react";

export default function NenvaChat() {
  const [messages,setMessages]=useState([]);
  const [value,setValue]=useState("");
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [proposal,setProposal]=useState(null);
  const [actionBusy,setActionBusy]=useState(false);
  async function send(e) {
    e.preventDefault();
    const message=value.trim();
    if(!message||busy)return;
    const next=[...messages,{role:"user",content:message}];
    setMessages(next);setValue("");setBusy(true);setError("");
    try {
      const result=await request("/nenva/chat",{method:"POST",body:JSON.stringify({message,history:messages.slice(-12)})});
      const extra=result.search_results?.length?"\\n\\n"+result.search_results.map(x=>"- "+x.title+" · KSh "+x.price_kes+" · "+x.vendor).join("\\n"):"";
      setMessages([...next,{role:"assistant",content:result.reply+extra}]);
      setProposal(result.proposed_action||null);
    } catch(err) {setError(err.message);setMessages(next);}
    finally {setBusy(false);}
  }
  async function confirmProposal(){if(!proposal)return;setActionBusy(true);setError("");try{const result=await request("/nenva/tasks/"+proposal.id+"/confirm",{method:"POST"});setMessages(old=>[...old,{role:"assistant",content:"Confirmed. Your "+result.service_request.service_key+" request has been submitted. Reference: "+result.service_request.id}]);setProposal(null)}catch(e){setError(e.message)}finally{setActionBusy(false)}}
  async function cancelProposal(){if(!proposal)return;setActionBusy(true);try{await request("/nenva/tasks/"+proposal.id+"/cancel",{method:"POST"});setProposal(null);setMessages(old=>[...old,{role:"assistant",content:"I cancelled that draft. Nothing was submitted."}])}catch(e){setError(e.message)}finally{setActionBusy(false)}}
  return <section className="workspace-panel nenva-chat">
    <div className="section-heading"><div><h2>Nenva assistant</h2><p>Ask about services, planning and everyday tasks.</p></div><Bot size={24}/></div>
    <div className="nenva-messages" aria-live="polite">
      {messages.length===0&&<div className="empty-state"><b>How can I help?</b><span>Try asking: “How do I send a parcel from Kerugoya to Nairobi?”</span></div>}
      {messages.map((m,i)=><div key={i} className={"nenva-message "+m.role}><b>{m.role==="user"?"You":"Nenva"}</b><p>{m.content}</p></div>)}
      {busy&&<div className="nenva-message assistant"><b>Nenva</b><p>Thinking…</p></div>}
    </div>
    {proposal&&<div className="nenva-proposal"><p className="eyebrow">REVIEW BEFORE SUBMITTING</p><b>{proposal.title}</b><p>{proposal.description}</p><small>{proposal.service_key.toUpperCase()}</small><div className="proposal-actions"><button className="primary-button" disabled={actionBusy} onClick={confirmProposal}>Confirm and submit request</button><button className="secondary-button" disabled={actionBusy} onClick={cancelProposal}>Cancel</button></div></div>}
    {error&&<p className="error-text">{error}</p>}
    <form className="nenva-composer" onSubmit={send}><input value={value} onChange={e=>setValue(e.target.value)} placeholder="Message Nenva…" maxLength={8000}/><button className="primary-button" disabled={busy||!value.trim()} aria-label="Send message"><Send size={17}/></button></form>
    <small className="muted">Nenva can provide guidance. Actions such as payments and bookings require separate confirmation and connected services.</small>
  </section>;
}

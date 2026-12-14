import { useState } from "react";
import { request } from "../lib/http.js";
import { Send, Bot } from "lucide-react";

export default function NenvaChat() {
  const [messages,setMessages]=useState([]);
  const [value,setValue]=useState("");
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  async function send(e) {
    e.preventDefault();
    const message=value.trim();
    if(!message||busy)return;
    const next=[...messages,{role:"user",content:message}];
    setMessages(next);setValue("");setBusy(true);setError("");
    try {
      const result=await request("/nenva/chat",{method:"POST",body:JSON.stringify({message,history:messages.slice(-12)})});
      setMessages([...next,{role:"assistant",content:result.reply}]);
    } catch(err) {setError(err.message);setMessages(next);}
    finally {setBusy(false);}
  }
  return <section className="workspace-panel nenva-chat">
    <div className="section-heading"><div><h2>Nenva assistant</h2><p>Ask about services, planning and everyday tasks.</p></div><Bot size={24}/></div>
    <div className="nenva-messages" aria-live="polite">
      {messages.length===0&&<div className="empty-state"><b>How can I help?</b><span>Try asking: “How do I send a parcel from Kerugoya to Nairobi?”</span></div>}
      {messages.map((m,i)=><div key={i} className={"nenva-message "+m.role}><b>{m.role==="user"?"You":"Nenva"}</b><p>{m.content}</p></div>)}
      {busy&&<div className="nenva-message assistant"><b>Nenva</b><p>Thinking…</p></div>}
    </div>
    {error&&<p className="error-text">{error}</p>}
    <form className="nenva-composer" onSubmit={send}><input value={value} onChange={e=>setValue(e.target.value)} placeholder="Message Nenva…" maxLength={8000}/><button className="primary-button" disabled={busy||!value.trim()} aria-label="Send message"><Send size={17}/></button></form>
    <small className="muted">Nenva can provide guidance. Actions such as payments and bookings require separate confirmation and connected services.</small>
  </section>;
}

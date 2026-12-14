import { useEffect, useState } from "react";
import { ArrowLeft, MapPin, BriefcaseBusiness, CheckCircle2 } from "lucide-react";
import { services } from "./services";

const API=(((import.meta as any).env.VITE_API_BASE_URL as string)||"https://pataplug-api.onrender.com").replace(/\/$/,"");

export default function ProviderSetup(){
 const [publicName,setPublicName]=useState("");
 const [bio,setBio]=useState("");
 const [serviceCode,setServiceCode]=useState("PDrive");
 const [title,setTitle]=useState("");
 const [description,setDescription]=useState("");
 const [price,setPrice]=useState("");
 const [busy,setBusy]=useState(false);
 const [message,setMessage]=useState("");
 const [error,setError]=useState("");
 const [requests,setRequests]=useState<any[]>([]);
 async function loadRequests(){const token=sessionStorage.getItem("pataplug_user_token");if(!token)return;try{const response=await fetch(API+"/api/provider/requests",{headers:{Authorization:"Bearer "+token}});const data=await response.json();if(response.ok)setRequests(data.items||[]);}catch{}}
 useEffect(()=>{loadRequests();},[]);
 useEffect(()=>{const token=sessionStorage.getItem("pataplug_user_token");if(!token||!navigator.geolocation)return;const watch=navigator.geolocation.watchPosition(position=>{fetch(API+"/api/provider/location",{method:"PATCH",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify({latitude:position.coords.latitude,longitude:position.coords.longitude})}).catch(()=>{});},()=>{}, {enableHighAccuracy:true,maximumAge:15000,timeout:20000});return()=>navigator.geolocation.clearWatch(watch);},[]);
 async function advanceRequest(request:any){const token=sessionStorage.getItem("pataplug_user_token");if(!token)return;try{const pending=request.status==="searching"||request.status==="offered";const response=await fetch(pending?API+"/api/provider/requests/"+request.id+"/accept":API+"/api/requests/"+request.id+"/status",{method:pending?"POST":"PATCH",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:pending?undefined:JSON.stringify({status:request.status==="accepted"?"arriving":request.status==="arriving"?"in_progress":"completed",note:"Provider updated the service status."})});const data=await response.json();if(!response.ok)throw new Error(data.detail||"Could not update this request.");setMessage(pending?"Request accepted. Update its status as you travel and complete the service.":"Request status updated to "+data.status+".");await loadRequests();}catch(err){setError(err instanceof Error?err.message:"Could not update request.");}}

 async function submit(e:React.FormEvent){
  e.preventDefault();const token=sessionStorage.getItem("pataplug_user_token");
  if(!token){window.location.assign("/login");return;}
  setBusy(true);setError("");setMessage("");
  const headers={"Content-Type":"application/json",Authorization:"Bearer "+token};
  try{
   const profile=await fetch(API+"/api/provider/profile",{method:"POST",headers,body:JSON.stringify({public_name:publicName,bio})});
   const p=await profile.json();if(!profile.ok)throw new Error(p.detail||"Could not save provider profile.");
   const offering=await fetch(API+"/api/provider/offerings",{method:"POST",headers,body:JSON.stringify({service_code:serviceCode,title:title||services.find(s=>s.code===serviceCode)?.name||serviceCode,description,base_price_minor:price?Math.round(Number(price)*100):null})});
   const o=await offering.json();if(!offering.ok)throw new Error(o.detail||"Could not save your service offering.");
   if(!navigator.geolocation)throw new Error("Your profile and service were saved. Enable location support in a browser to go online.");
   const position=await new Promise<GeolocationPosition>((resolve,reject)=>navigator.geolocation.getCurrentPosition(resolve,reject,{enableHighAccuracy:true,timeout:12000}));
   const location=await fetch(API+"/api/provider/location",{method:"PATCH",headers,body:JSON.stringify({latitude:position.coords.latitude,longitude:position.coords.longitude})});
   const l=await location.json();if(!location.ok)throw new Error(l.detail||"Profile saved, but location could not be updated.");
   const availability=await fetch(API+"/api/provider/availability",{method:"PATCH",headers,body:JSON.stringify({availability_status:"available"})});
   const av=await availability.json();if(!availability.ok)throw new Error(av.detail||"Profile saved, but availability could not be updated.");
   setMessage("Your provider profile and service are saved. Your profile is pending verification; customers will see you after approval.");
  }catch(err){setError(err instanceof Error?err.message:"Could not complete provider setup.");}
  finally{setBusy(false);}
 }
 return <main className="provider-setup-shell"><header><a href="/" className="provider-back"><ArrowLeft size={16}/> PataPlug</a><span>PROVIDER WORKSPACE</span></header><section className="provider-setup-card"><div className="provider-setup-icon"><BriefcaseBusiness size={22}/></div><span className="provider-kicker">OFFER SERVICES ON PATAPLUG</span><h1>Set up your provider profile</h1><p>Use the same account as a customer. Add the service you provide and share your live location when you are ready to receive requests.</p><form onSubmit={submit}><label>Public name<input required minLength={2} value={publicName} onChange={e=>setPublicName(e.target.value)} placeholder="Name customers will see"/></label><label>About you<textarea value={bio} onChange={e=>setBio(e.target.value)} maxLength={2000} placeholder="Experience, service area and what you offer"/></label><div className="provider-form-divider">YOUR FIRST SERVICE</div><label>Service module<select value={serviceCode} onChange={e=>setServiceCode(e.target.value)}>{services.map(s=><option key={s.code} value={s.code}>{s.code} · {s.name}</option>)}</select></label><label>Service title<input required value={title} onChange={e=>setTitle(e.target.value)} placeholder="e.g. Taxi rides, home cleaning"/></label><label>Service description<textarea value={description} onChange={e=>setDescription(e.target.value)} placeholder="Describe what customers can request"/></label><label>Starting price (KES, optional)<input type="number" min="0" step="0.01" value={price} onChange={e=>setPrice(e.target.value)} placeholder="Leave blank for quote-based services"/></label><div className="provider-location-note"><MapPin size={17}/><span>We request your current location when you submit. Your exact coordinates are used for nearby matching and are not displayed as a public address.</span></div>{error&&<div className="provider-error" role="alert">{error}</div>}{message&&<div className="provider-success"><CheckCircle2 size={17}/>{message}</div>}<button disabled={busy}>{busy?"Saving your provider profile…":"Save profile and go online"}</button></form><section className="provider-inbox"><div><span className="provider-kicker">LIVE REQUESTS</span><h2>Requests for your services</h2></div><button type="button" className="provider-refresh" onClick={loadRequests}>Refresh</button>{requests.length?requests.map((request:any)=><article key={request.id}><div><strong>{request.service_code} · {request.reference}</strong><small>{request.pickup_label||"Pickup not specified"}{request.destination_label?" → "+request.destination_label:""}</small><small>{request.estimated_arrival_minutes?request.estimated_arrival_minutes+" min estimated arrival":""} {request.quoted_amount_minor!=null?"· KSh "+(request.quoted_amount_minor/100).toFixed(2):""}</small></div><button type="button" onClick={()=>advanceRequest(request)}>{request.status==="searching"||request.status==="offered"?"Accept request":request.status==="accepted"?"Mark arrived":request.status==="arriving"?"Start service":"Complete service"}</button></article>):<p>No open requests have been sent to your services yet.</p>}</section></section></main>;
}

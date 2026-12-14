import { useEffect, useState } from "react";
import { request } from "../lib/http.js";
import { workflows } from "../config/serviceWorkflows.js";
import { ClipboardList, RefreshCw, MapPin } from "lucide-react";
import NenvaChat from "./NenvaChat.jsx";
import PPayCheckout from "../services/ppay/Checkout.jsx";
import MarketplaceWorkspace from "../services/marketplace/MarketplaceWorkspace.jsx";

export default function ServiceWorkspace({ service }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [values, setValues] = useState({});
  const [notice, setNotice] = useState("");
  const [tracking, setTracking] = useState(null);
  const config = workflows[service.id] || { heading: "Create a request", fields: [] };
  const endpoint = service.id === "psend" ? "/psend/shipments"
    : service.id === "pdrive" ? "/pdrive/rides"
    : "/services/" + service.id;

  async function load() {
    if (service.id === "nenva") { setLoading(false); return; }
    setLoading(true); setError("");
    try { const data = await request(endpoint); setItems(data.items || []); }
    catch (e) { setError(e.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { load(); }, [service.id]);
  useEffect(() => { const id=tracking?.delivery?.id||tracking?.ride?.id; if(!id)return; const path=service.id==="psend"?"/psend/shipments/"+id+"/tracking":"/pdrive/rides/"+id+"/tracking"; const timer=setInterval(()=>request(path).then(setTracking).catch(()=>{}),10000); return ()=>clearInterval(timer); }, [tracking?.delivery?.id,tracking?.ride?.id,service.id]);


  function setField(key, value) { setValues(old => ({ ...old, [key]: value })); }
  async function showTracking(id) { try { const kind=service.id==="psend"?"deliveries":"rides"; setTracking(await request(service.id==="psend"?"/psend/shipments/"+id+"/tracking":"/pdrive/rides/"+id+"/tracking")); } catch(e) { setError(e.message); } }

  async function create(e) {
    e.preventDefault(); setSaving(true); setError(""); setNotice("");
    let body;
    if (service.id === "psend") {
      body = { sender_name: values.sender_name, sender_phone: values.sender_phone,
        pickup_address: values.pickup_address, recipient_name: values.recipient_name,
        recipient_phone: values.recipient_phone, delivery_address: values.delivery_address,
        parcel_type: values.parcel_type, instructions: values.instructions || null };
    } else if (service.id === "pdrive") {
      const map = { "Taxi": "taxi", "Boda boda": "boda", "Tuk-tuk": "tuk_tuk", "Car hire": "car_hire" };
      body = { pickup: values.pickup, destination: values.destination, vehicle_type: map[values.vehicle_type] || values.vehicle_type };
    } else {
      const title = values.task || values.event || values.opportunity || values.subject || values.service_type || values.items || values.subject || config.heading;
      body = { title: String(title).slice(0, 180), description: Object.entries(values).map(([k,v]) => k.replaceAll("_"," ") + ": " + v).join("\n"), metadata: values };
    }
    try {
      const result = await request(endpoint, { method: "POST", body: JSON.stringify(body) });
      setValues({});
      setNotice(service.id === "psend" ? "Shipment created. Tracking code: " + result.tracking_code
        : service.id === "pdrive" ? "Ride request submitted. A driver has not yet been assigned."
        : "Request saved to your account.");
      await load();
    } catch (e) { setError(e.message); }
    finally { setSaving(false); }
  }

  if (service.id === "nenva") return <NenvaChat />;
  if (service.id === "ppay") return <PPayCheckout />;
  if (service.id === "pfood" || service.id === "pmart") return <MarketplaceWorkspace serviceKey={service.id} />;

  return <section className="workspace-panel">
    <div className="section-heading"><div><h2>{config.heading}</h2><p>Enter the details below. Your activity is saved to your account.</p></div><button type="button" className="icon-button" onClick={load} aria-label="Refresh"><RefreshCw size={17}/></button></div>
    <form className="request-form" onSubmit={create}>
      <div className="request-fields">{config.fields.map(([key,label,type,options]) =>
        <label key={key} className={type === "textarea" ? "field-wide" : ""}>{label}
          {type === "select" ? <select required value={values[key] || ""} onChange={e => setField(key,e.target.value)}><option value="">Choose…</option>{options.map(o => <option key={o}>{o}</option>)}</select>
          : type === "textarea" ? <textarea rows="3" value={values[key] || ""} onChange={e => setField(key,e.target.value)} placeholder={label}/>
          : <input required type={type || "text"} value={values[key] || ""} onChange={e => setField(key,e.target.value)} placeholder={label}/>}
        </label>)}</div>
      <button className="primary-button" disabled={saving}>{saving ? "Submitting…" : service.id === "psend" ? "Create shipment" : service.id === "pdrive" ? "Request ride" : service.id === "ppay" ? "Submit payment enquiry" : "Submit request"}</button>
    </form>
    {service.id === "ppay" && <p className="muted">This submits a payment enquiry only. No money is collected or transferred here.</p>}
    {notice && <p className="success-text">{notice}</p>}{error && <p className="error-text">{error}</p>}
    <div className="section-heading activity-heading"><div><h2>Your activity</h2><p>Requests and their current status.</p></div></div>
    {loading ? <p className="muted">Loading…</p> : items.length === 0 ? <div className="empty-state"><ClipboardList size={28}/><b>No activity yet</b><span>Your submitted requests will appear here.</span></div>
: <div className="activity-list">{items.map(x => <article key={x.id} className="activity-row"><div><b>{x.tracking_code ? "Shipment " + x.tracking_code : x.title || (x.pickup + " → " + x.destination)}</b><p>{x.description || x.delivery_address || (x.pickup && x.destination ? x.pickup + " to " + x.destination : "")}</p><small>{x.created_at ? new Date(x.created_at).toLocaleString() : ""}</small>{x.tracking_code && <small className="tracking-label"><MapPin size={12}/> Tracking: {x.tracking_code}</small>}{(service.id==="psend"||service.id==="pdrive")&&<button type="button" className="text-button" onClick={()=>showTracking(x.id)}>View live status</button>}</div><div className="activity-status"><span className={"status status-" + (x.status || "pending")}>{(x.status || "pending").replaceAll("_"," ")}</span></div></article>)}</div>}
    {tracking && <div className="tracking-panel"><div className="section-heading"><h3>Live tracking details</h3><button className="text-button" onClick={()=>setTracking(null)}>Close</button></div>{(() => { const item=tracking.delivery||tracking.ride; return <><b>Status: {item?.status?.replaceAll("_"," ")}</b><p>{item?.courier_name||item?.driver_name||"Waiting for a provider to accept this request"}</p>{item?.latitude!=null&&item?.longitude!=null?<p><MapPin size={15}/> Latest location: {Number(item.latitude).toFixed(5)}, {Number(item.longitude).toFixed(5)} · <a href={"https://www.google.com/maps?q="+item.latitude+","+item.longitude} target="_blank" rel="noreferrer">Open map</a></p>:<p className="muted">Provider location will appear after they share it.</p>}<ol>{(tracking.events||[]).map((ev,i)=><li key={i}><b>{ev.status.replaceAll("_"," ")}</b> · {new Date(ev.created_at).toLocaleString()}<p>{ev.note}</p></li>)}</ol></>})()}</div>}
  </section>;
}

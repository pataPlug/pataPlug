import {useState} from "react";
import "./PMovePage.css";
import {PMoveMap} from "./PMoveMap.js";
import {apiPost} from "../../core/api.js";

const rides=[
  {id:"boda",name:"PMove Boda",meta:"Motorcycle ride",fare:250,icon:"◉"},
  {id:"mini",name:"PMove Mini",meta:"Affordable car ride",fare:480,icon:"▱"},
  {id:"standard",name:"PMove Standard",meta:"Comfortable car ride",fare:650,icon:"▰"}
];

type BookingResult={booking:{reference:string;status:string;fare:string|number};message:string};
const validKenyanPhone=(value:string)=>/^(?:\\+254|254|0)7\\d{8}$/.test(value.replace(/[\\s-]/g,""));

export function PMovePage(){
  const [name,setName]=useState("");
  const [phone,setPhone]=useState("");
  const [pickup,setPickup]=useState("");
  const [dropoff,setDropoff]=useState("");
  const [selected,setSelected]=useState("boda");
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [result,setResult]=useState<BookingResult|null>(null);
  const ride=rides.find(r=>r.id===selected)||rides[0];

  async function bookRide(){
    if(!validKenyanPhone(phone)){setError("Enter a valid Kenyan mobile number, for example 0712345678 or +254712345678.");return;}
    setBusy(true);setError("");setResult(null);
    try{
      const response=await apiPost<BookingResult>("/api/v1/pmove/bookings",{
        customerName:name,customerPhone:phone.replace(/[\\s-]/g,""),pickup,destination:dropoff,rideType:selected
      });
      setResult(response);
    }catch(e){setError(e instanceof Error?e.message:"Unable to submit ride request.");}
    finally{setBusy(false);}
  }

  if(result)return <section className="pp-pmove-result">
    <div className="pp-pmove-result-icon">✓</div>
    <h1>Ride request received</h1>
    <p>{result.message}</p>
    <div className="pp-pmove-reference"><span>Booking reference</span><strong>{result.booking.reference}</strong></div>
    <div className="pp-pmove-reference"><span>Starting fare</span><strong>KES {Number(result.booking.fare).toLocaleString("en-KE")}</strong></div>
    <button className="pp-btn-amber" style={{width:"100%",marginTop:18}} onClick={()=>setResult(null)}>Back to PMove</button>
  </section>;

  return <>
    <div className="pp-heading"><div style={{display:"flex",alignItems:"center",gap:8}}><span style={{color:"var(--pp-green)",fontSize:20}}>‹</span><h1>PMove Rides</h1></div></div>
    <div className="pp-pmove-intro"><strong>Where would you like to go?</strong><span>Enter your trip details to request a ride.</span></div>
    <PMoveMap pickup={pickup} destination={dropoff} onPickupChange={setPickup} onDestinationChange={setDropoff}/>
    <div className="pp-route-form">
      <div className="pp-field"><label>Passenger name</label><input className="pp-input" value={name} onChange={e=>setName(e.target.value)} placeholder="Your full name" autoComplete="name"/></div>
      <div className="pp-field"><label>Mobile number</label><input className="pp-input" value={phone} onChange={e=>setPhone(e.target.value)} placeholder="07XX XXX XXX" inputMode="tel" autoComplete="tel"/></div>
      <div className="pp-field"><label>Pickup location</label><input className="pp-input" value={pickup} onChange={e=>setPickup(e.target.value)} placeholder="Where should the driver pick you up?"/></div>
      <div className="pp-field"><label>Destination</label><input className="pp-input" value={dropoff} onChange={e=>setDropoff(e.target.value)} placeholder="Where are you going?"/></div>
    </div>
    <div className="pp-pmove-section-title">Choose your ride</div>
    <div className="pp-ride-list">{rides.map(r=><button type="button" key={r.id} className={"pp-ride "+(selected===r.id?"selected":"")} onClick={()=>setSelected(r.id)}>
      <span style={{display:"flex",alignItems:"center",gap:10}}><span className="pp-pmove-vehicle">{r.icon}</span><span><span className="pp-ride-name">{r.name}</span><span className="pp-ride-meta">{r.meta}</span></span></span>
      <span className="pp-ride-fare"><small>From</small>KES {r.fare.toLocaleString("en-KE")}</span>
    </button>)}</div>
    <p className="pp-pmove-fare-note">Displayed prices are starting fares, not a confirmed trip quote. The final fare must be agreed before the trip starts.</p>
    {error&&<div className="pp-toast" role="alert">{error}</div>}
    <button className="pp-btn-amber" style={{width:"100%",marginTop:12}} disabled={busy||!name.trim()||!validKenyanPhone(phone)||pickup.trim().length<3||dropoff.trim().length<3} onClick={bookRide}>{busy?"Sending request…":`Request ${ride.name} · From KES ${ride.fare}`}</button>
    <p className="pp-pmove-footnote">Submitting creates a ride request only. Driver matching, live driver tracking and in-app ride payment are not connected yet.</p>
  </>;
}

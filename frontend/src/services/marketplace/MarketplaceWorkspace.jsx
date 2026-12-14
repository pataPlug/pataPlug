import {useEffect,useState} from "react";
import {request} from "../../lib/http.js";
import PPayCheckout from "../ppay/Checkout.jsx";
import {ShoppingBag,Plus,Minus,ArrowLeft,RefreshCw} from "lucide-react";
export default function MarketplaceWorkspace({serviceKey}){
 const [items,setItems]=useState([]),[cart,setCart]=useState({}),[address,setAddress]=useState(""),[notes,setNotes]=useState("");
 const [loading,setLoading]=useState(true),[busy,setBusy]=useState(false),[error,setError]=useState(""),[order,setOrder]=useState(null);
 async function load(){setLoading(true);setError("");try{const r=await request("/marketplace/listings?service_key="+serviceKey);setItems(r.items||[])}catch(e){setError(e.message)}finally{setLoading(false)}}
 useEffect(()=>{load()},[serviceKey]);
 const count=Object.values(cart).reduce((a,b)=>a+b,0);
 const total=items.reduce((s,x)=>s+(Number(x.price_kes||0)*(cart[x.id]||0)),0);
 function change(id,delta){setCart(old=>{const next={...old},n=(next[id]||0)+delta;if(n<=0)delete next[id];else next[id]=n;return next})}
 async function checkout(){setBusy(true);setError("");try{const result=await request("/orders",{method:"POST",body:JSON.stringify({service_key:serviceKey,items:Object.entries(cart).map(([listing_id,quantity])=>({listing_id,quantity})),delivery_address:address,notes})});setOrder(result)}catch(e){setError(e.message)}finally{setBusy(false)}}
 if(order)return <section className="workspace-panel"><button className="text-button" onClick={()=>{setOrder(null);setCart({})}}><ArrowLeft size={16}/> Back to listings</button><h2>Order created</h2><p>Your order is {order.status}. Pay to complete checkout.</p><PPayCheckout order={order}/></section>;
 return <section className="workspace-panel"><div className="section-heading"><div><h2>{serviceKey==="pfood"?"Food vendors":"Marketplace"}</h2><p>Browse available listings and place an order.</p></div><button className="icon-button" onClick={load}><RefreshCw size={16}/></button></div>
 {loading?<p className="muted">Loading listings…</p>:items.length===0?<div className="empty-state"><ShoppingBag size={28}/><b>No listings yet</b><span>Vendors will appear here when they publish products.</span></div>:<div className="market-grid">{items.map(x=><article className="market-card" key={x.id}>{x.image_url?<img src={x.image_url} alt={x.title}/>:<div className="market-placeholder"><ShoppingBag/></div>}<div className="market-card-body"><b>{x.title}</b><p>{x.description||x.category||x.provider_name}</p><strong>KSh {Number(x.price_kes||0).toLocaleString("en-KE")}</strong><small>{x.provider_name} · {x.county||"Kenya"}{x.stock_quantity!=null?" · "+x.stock_quantity+" left":""}</small><div className="quantity-control"><button onClick={()=>change(x.id,-1)}><Minus size={15}/></button><span>{cart[x.id]||0}</span><button disabled={x.stock_quantity!=null&&(cart[x.id]||0)>=x.stock_quantity} onClick={()=>change(x.id,1)}><Plus size={15}/></button></div></div></article>)}</div>}
 {count>0&&<div className="cart-checkout"><div><b>{count} items</b><strong>KSh {total.toLocaleString("en-KE")}</strong></div><label>Delivery address<input value={address} onChange={e=>setAddress(e.target.value)} placeholder="Enter delivery address"/></label><label>Order notes (optional)<input value={notes} onChange={e=>setNotes(e.target.value)}/></label><button className="primary-button" disabled={busy||address.trim().length<5} onClick={checkout}>{busy?"Creating order…":"Continue to payment"}</button></div>}
 {error&&<p className="error-text">{error}</p>}</section>;
}
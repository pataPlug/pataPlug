import {useState} from "react";
import {request} from "../../lib/http.js";
import {CreditCard,RefreshCw,ShieldCheck} from "lucide-react";
export default function PPayCheckout({order=null,onPaid=null}){
 const [amount,setAmount]=useState(order?.total_kes||"");
 const [phone,setPhone]=useState("");
 const [payment,setPayment]=useState(null);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 async function start(e){e.preventDefault();setBusy(true);setError("");try{const key=crypto.randomUUID();const result=await request("/ppay/payment-intents",{method:"POST",body:JSON.stringify({amount_kes:Number(amount),phone_number:phone,order_id:order?.id||null,idempotency_key:key})});setPayment(result);}catch(e){setError(e.message)}finally{setBusy(false)}}
 async function refresh(){if(!payment?.id)return;setBusy(true);try{const result=await request("/ppay/payment-intents/"+payment.id);setPayment(result);if(result.status==="succeeded"&&onPaid)onPaid(result);}catch(e){setError(e.message)}finally{setBusy(false)}}
 return <section className="workspace-panel ppay-panel"><div className="section-heading"><div><p className="eyebrow">SECURE CHECKOUT</p><h2>Pay with M-Pesa</h2><p>Safaricom STK Push. Confirm the prompt on your phone.</p></div><CreditCard size={25}/></div>
 {order&&<div className="checkout-order"><span>Order total</span><b>KSh {Number(order.total_kes).toLocaleString("en-KE")}</b></div>}
 {!payment?<form className="request-form" onSubmit={start}><label>Amount (KES)<input required type="number" min="1" step="1" value={amount} onChange={e=>setAmount(e.target.value)} disabled={!!order}/></label><label>M-Pesa phone number<input required type="tel" placeholder="0712345678" value={phone} onChange={e=>setPhone(e.target.value)}/></label><button className="primary-button" disabled={busy||!amount||!phone}>{busy?"Sending request…":"Send STK Push"}</button></form>:<div className="payment-result"><ShieldCheck size={28}/><h3>{payment.status==="succeeded"?"Payment confirmed":payment.status==="failed"?"Payment not completed":"Check your phone"}</h3><p>{payment.customer_message||payment.result_desc||"Enter your M-Pesa PIN to approve the payment, then refresh the status."}</p><p className="muted">Status: {payment.status}</p>{payment.status==="pending"&&<button className="secondary-button" onClick={refresh} disabled={busy}><RefreshCw size={16}/> Check payment status</button>}</div>}
 {error&&<p className="error-text">{error}</p>}<small className="muted">Never share your M-Pesa PIN. PataPlug will not ask you to tell it your PIN.</small></section>;
}
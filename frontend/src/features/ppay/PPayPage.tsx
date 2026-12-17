import {useMemo,useState} from "react";

type Action="Deposit"|"Withdraw"|"Send Money";
type Screen="home"|"action"|"review"|"result"|"transactions";
type Tx={id:string;title:string;date:string;amount:number;status:"PENDING"|"COMPLETED"|"FAILED";reference:string};
const money=(n:number)=>new Intl.NumberFormat("en-KE",{style:"currency",currency:"KES",minimumFractionDigits:2}).format(n);
const actions:{label:Action;icon:string;description:string}[]=[
 {label:"Deposit",icon:"↓",description:"Add money to PPay"},
 {label:"Withdraw",icon:"↑",description:"To your M-PESA"},
 {label:"Send Money",icon:"↗",description:"To a mobile number"}
];
export function PPayPage(){
 const [screen,setScreen]=useState<Screen>("home");
 const [action,setAction]=useState<Action>("Deposit");
 const [phone,setPhone]=useState("");
 const [amount,setAmount]=useState("");
 const [reference,setReference]=useState("");
 const [showBalance,setShowBalance]=useState(true);
 const [error,setError]=useState("");
 const [transactions]=useState<Tx[]>([]);
 const numericAmount=Number(amount);
 const validPhone=/^(?:\\+?254|0)?7\\d{8}$/.test(phone.replace(/[\\s-]/g,""));
 const validAmount=Number.isFinite(numericAmount)&&numericAmount>=1&&Number.isInteger(numericAmount);
 const balanceLabel="Balance unavailable";
 const start=(next:Action)=>{setAction(next);setPhone("");setAmount("");setError("");setScreen("action");};
 const review=(e:React.FormEvent)=>{e.preventDefault();if(!validPhone){setError("Enter a valid Kenyan mobile number.");return;}if(!validAmount){setError("Enter an amount of at least KES 1.");return;}setError("");setScreen("review");};
 const submit=()=>{setReference("PP-"+Date.now().toString().slice(-8));setError("PPay payment processing is not connected yet. No money has been requested or moved.");setScreen("result");};
 const title=action==="Deposit"?"Deposit to PPay":action==="Withdraw"?"Withdraw to M-PESA":"Send Money";
 const phoneLabel=action==="Deposit"?"M-PESA phone number":"Recipient phone number";
 const description=action==="Deposit"?"You will receive an STK Push on your phone. Enter your M-PESA PIN on your phone to approve it.":"Review the recipient and amount carefully before continuing.";
 const formatted=useMemo(()=>money(numericAmount||0),[numericAmount]);
 return <div className="ppay-app">
  <header className="ppay-heading"><div><div className="ppay-eyebrow">PATAPLUG MONEY</div><h1>PPay</h1><p>Simple, secure mobile money.</p></div><button className="ppay-profile" type="button" aria-label="Profile">DU</button></header>
  {screen==="home"&&<>
   <section className="ppay-balance"><div className="ppay-balance-top"><span>PPay wallet balance</span><button type="button" onClick={()=>setShowBalance(v=>!v)}>{showBalance?"Hide":"Show"}</button></div><div className="ppay-balance-value">{showBalance?balanceLabel:"••••••••"}</div><div className="ppay-balance-foot">KES · PataPlug Wallet</div></section>
   <section className="ppay-actions"><div className="ppay-section-head"><h2>Money services</h2></div><div className="ppay-action-grid">{actions.map(item=><button type="button" className="ppay-action" key={item.label} onClick={()=>start(item.label)}><span className="ppay-action-icon">{item.icon}</span><b>{item.label}</b><small>{item.description}</small></button>)}</div></section>
   <section className="ppay-shortcuts"><h2>More from PPay</h2><div className="ppay-shortcut-row"><span className="ppay-shortcut-icon">▤</span><span><b>Transaction history</b><small>View your money activity</small></span><button type="button" onClick={()=>setScreen("transactions")}>›</button></div><div className="ppay-shortcut-row"><span className="ppay-shortcut-icon">ⓘ</span><span><b>Help & support</b><small>Get help with PPay</small></span><button type="button" onClick={()=>setError("PPay support information will appear here.")}>›</button></div></section>
  </>}
  {screen==="action"&&<section className="ppay-panel"><button className="ppay-back" type="button" onClick={()=>setScreen("home")}>← Back to PPay</button><div className="ppay-panel-heading"><span className="ppay-action-icon">{actions.find(a=>a.label===action)?.icon}</span><div><h2>{title}</h2><p>{action==="Deposit"?"Add money from your M-PESA account.":action==="Withdraw"?"Move money from PPay to your M-PESA account.":"Transfer money to another Kenyan mobile number."}</p></div></div><form onSubmit={review} className="ppay-form"><label>{phoneLabel}<div className="ppay-phone"><span>+254</span><input value={phone} onChange={e=>setPhone(e.target.value)} placeholder="7XX XXX XXX" inputMode="tel" autoComplete="tel" required /></div></label><label>Amount<div className="ppay-amount-input"><span>KES</span><input type="number" min="1" step="1" value={amount} onChange={e=>setAmount(e.target.value)} placeholder="0.00" required /></div></label><div className="ppay-quick"><span>Quick amount</span><div>{[100,500,1000,2500,5000].map(n=><button type="button" key={n} onClick={()=>setAmount(String(n))}>{n.toLocaleString("en-KE")}</button>)}</div></div><p className="ppay-guidance">ⓘ {description}</p>{error&&<p className="ppay-error">{error}</p>}<button className="ppay-primary" type="submit">Review {action.toLowerCase()}</button></form></section>}
  {screen==="review"&&<section className="ppay-panel"><button className="ppay-back" type="button" onClick={()=>setScreen("action")}>← Edit details</button><h2>Confirm {action.toLowerCase()}</h2><p className="ppay-subtitle">Please check the details before continuing.</p><div className="ppay-review-amount">{formatted}</div><div className="ppay-review-row"><span>{action==="Deposit"?"From":"To"}</span><b>+254 {phone}</b></div><div className="ppay-review-row"><span>Payment method</span><b>M-PESA</b></div><div className="ppay-review-row"><span>Transaction type</span><b>{action}</b></div><p className="ppay-guidance">{action==="Deposit"?"An M-PESA STK prompt will be sent to the number above when payments are enabled. Your M-PESA PIN is entered only on your phone.":"Your request will be sent for secure processing when PPay payments are enabled."}</p><button className="ppay-primary" type="button" onClick={submit}>Confirm and continue</button></section>}
  {screen==="result"&&<section className="ppay-panel ppay-result"><span className="ppay-result-icon">i</span><h2>Payment service not connected</h2><p>{error}</p><div className="ppay-review-row"><span>Request reference</span><b>{reference}</b></div><p className="ppay-guidance">No money has been deducted, transferred or deposited. This screen will show the real Safaricom payment status once the PPay integration is enabled.</p><button className="ppay-primary" type="button" onClick={()=>setScreen("home")}>Back to PPay</button></section>}
  {screen==="transactions"&&<section className="ppay-panel"><button className="ppay-back" type="button" onClick={()=>setScreen("home")}>← Back to PPay</button><h2>Transaction history</h2><p className="ppay-subtitle">Your deposits, withdrawals and transfers.</p>{transactions.length===0?<div className="ppay-empty"><span>▤</span><b>No transactions yet</b><small>Your completed PPay activity will appear here.</small></div>:transactions.map(tx=><div className="ppay-shortcut-row" key={tx.id}><span className="ppay-shortcut-icon">↔</span><span><b>{tx.title}</b><small>{tx.date} · {tx.reference} · {tx.status}</small></span><b>{money(tx.amount)}</b></div>)}</section>}
  {error&&screen==="home"&&<div className="ppay-inline-note">{error}<button onClick={()=>setError("")}>Dismiss</button></div>}
  <div className="ppay-brand-note">PataPlug · One platform. Many possibilities.</div>
 </div>;
}

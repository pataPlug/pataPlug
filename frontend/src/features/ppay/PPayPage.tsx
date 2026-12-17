import {useState} from "react";

type Action="Deposit"|"Withdraw"|"Send Money";

const transactions=[
  {title:"Money received",detail:"Today · 10:42 AM · C2B",amount:"+ KES 2,500.00",kind:"in"},
  {title:"Sent to 0712 345 678",detail:"Yesterday · 4:18 PM · B2C",amount:"− KES 850.00",kind:"out"},
  {title:"Wallet deposit",detail:"Yesterday · 9:06 AM · C2B",amount:"+ KES 1,000.00",kind:"in"},
];

export function PPayPage(){
  const[action,setAction]=useState<Action>("Deposit");
  const[phone,setPhone]=useState("");
  const[amount,setAmount]=useState("");
  const[hide,setHide]=useState(false);
  const[preview,setPreview]=useState(false);
  const[notice,setNotice]=useState("");

  const choose=(next:Action)=>{setAction(next);setPreview(false);setNotice("");};
  const phoneLabel=action==="Deposit"?"M-PESA phone number":"Recipient phone number";
  const buttonLabel=action==="Deposit"?"Continue to deposit":action==="Withdraw"?"Continue to withdraw":"Continue to send";
  const submit=(event:React.FormEvent<HTMLFormElement>)=>{event.preventDefault();setPreview(true);setNotice("Demo preview only. No money has moved.");};

  return <div className="pp-pay-page">
    <div className="pp-heading">
      <div><h1>PPay</h1><p>Your money, made simple.</p></div>
      <span className="pp-pay-avatar" aria-label="Wallet">P</span>
    </div>

    <section className="pp-pay-balance">
      <div className="pp-row"><span>Available balance</span><button type="button" onClick={()=>setHide(v=>!v)}>{hide?"Show balance":"Hide balance"}</button></div>
      <div className="pp-pay-amount">{hide?"KES ••••••":"KES 14,850.00"}</div>
      <div className="pp-pay-account">PPay wallet · KES</div>
    </section>

    <section className="pp-pay-actions" aria-label="Wallet actions">
      {(["Deposit","Withdraw","Send Money"] as Action[]).map((item,index)=><button type="button" key={item} className={action===item?"selected":""} onClick={()=>choose(item)}>
        <span className="pp-pay-action-icon">{index===0?"↓":index===1?"↑":"↗"}</span><b>{item}</b>
      </button>)}
    </section>

    <section className="pp-card pp-pay-form-card">
      <div className="pp-pay-form-heading"><h2>{action}</h2><p>{action==="Deposit"?"Add money to your PPay wallet.":action==="Withdraw"?"Move money from PPay to your phone.":"Send money to any mobile number."}</p></div>
      <form className="pp-form" onSubmit={submit}>
        <div className="pp-field"><label htmlFor="ppay-phone">{phoneLabel}</label><input id="ppay-phone" className="pp-input" type="tel" inputMode="tel" placeholder="07XX XXX XXX" value={phone} onChange={e=>setPhone(e.target.value)} required /></div>
        <div className="pp-field"><label htmlFor="ppay-amount">Amount</label><div className="pp-pay-amount-input"><span>KES</span><input id="ppay-amount" className="pp-input amount" type="number" min="1" step="1" placeholder="0.00" value={amount} onChange={e=>setAmount(e.target.value)} required /></div></div>
        <div className="pp-pay-note">{action==="Deposit"?"C2B · You will approve the payment on your phone.":"B2C · Confirm the recipient number before proceeding."}</div>
        <button className="pp-btn-green pp-pay-submit" type="submit">{buttonLabel}</button>
      </form>
    </section>

    {preview&&<section className="pp-card pp-pay-preview">
      <div className="pp-row"><h2>Review {action.toLowerCase()}</h2><span className="pp-pay-demo-tag">Demo</span></div>
      <div className="pp-pay-preview-line"><span>{action==="Deposit"?"From": "To"}</span><b>{phone}</b></div>
      <div className="pp-pay-preview-line"><span>Amount</span><b>KES {Number(amount||0).toLocaleString("en-KE",{minimumFractionDigits:2})}</b></div>
      <div className="pp-pay-preview-line"><span>Payment type</span><b>{action==="Deposit"?"C2B":"B2C"}</b></div>
      <p className="pp-pay-disclaimer">This is a preview. Live payment processing is not connected yet.</p>
      <button type="button" className="pp-btn-light pp-pay-dismiss" onClick={()=>setPreview(false)}>Close preview</button>
    </section>}

    <section className="pp-pay-transactions">
      <div className="pp-row"><h2>Recent transactions</h2><button type="button" onClick={()=>setNotice("Showing the latest sample transactions.")}>See all</button></div>
      <div className="pp-card pp-pay-transaction-list">{transactions.map((tx,i)=><div className="pp-pay-transaction" key={i}>
        <span className={"pp-pay-tx-icon "+tx.kind}>{tx.kind==="in"?"↓":"↗"}</span>
        <span className="pp-pay-tx-copy"><b>{tx.title}</b><small>{tx.detail}</small></span>
        <b className={tx.kind==="in"?"positive":"negative"}>{tx.amount}</b>
      </div>)}</div>
    </section>
    {notice&&<div className="pp-toast">{notice}</div>}
  </div>;
}

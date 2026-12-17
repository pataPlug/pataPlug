import {useMemo,useState} from "react";

type Action="Deposit"|"Withdraw"|"Send Money";
type Transaction={title:string;detail:string;reference:string;amount:string;kind:"in"|"out"};
const transactions:Transaction[]=[
  {title:"Money received",detail:"Today · 10:42 AM",reference:"SLH89K2P1Q",amount:"+ KES 2,500.00",kind:"in"},
  {title:"Sent to 0712 345 678",detail:"Yesterday · 4:18 PM",reference:"B2C77M1P0X",amount:"− KES 850.00",kind:"out"},
  {title:"Wallet deposit",detail:"Yesterday · 9:06 AM",reference:"C2B92TIV8M",amount:"+ KES 1,000.00",kind:"in"},
];
const quickAmounts=[500,1000,2500,5000];
const recipients=[{initials:"KO",name:"Kevin O."},{initials:"JW",name:"Jane Wanjiku"},{initials:"88",name:"KPLC Token"},{initials:"54",name:"Naivas Till"}];

export function PPayPage(){
  const[action,setAction]=useState<Action>("Deposit");
  const[phone,setPhone]=useState("");
  const[amount,setAmount]=useState("");
  const[hide,setHide]=useState(false);
  const[preview,setPreview]=useState(false);
  const[notice,setNotice]=useState("");
  const formattedAmount=useMemo(()=>Number(amount||0).toLocaleString("en-KE",{minimumFractionDigits:2,maximumFractionDigits:2}),[amount]);
  const choose=(next:Action)=>{setAction(next);setPreview(false);setNotice("");};
  const submit=(event:React.FormEvent<HTMLFormElement>)=>{event.preventDefault();setPreview(true);setNotice("Demo mode · This is a simulation. No money has moved.");};
  const phoneLabel=action==="Deposit"?"M-PESA phone number":"Recipient phone number";
  const guidance=action==="Deposit"?"You will receive an M-PESA prompt on your phone.":"Check the phone number carefully before continuing.";
  const buttonLabel=action==="Deposit"?"Continue to deposit":action==="Withdraw"?"Continue to withdraw":"Continue to send";

  return <div className="pp-pay-page">
    <div className="pp-pay-page-heading">
      <div><h1>PPay</h1><p>Your money, made simple.</p></div>
      <div className="pp-pay-user"><span>Nairobi</span><b>DU</b></div>
    </div>
    <div className="pp-pay-layout">
      <div className="pp-pay-left">
        <section className="pp-pay-balance">
          <div className="pp-pay-wallet-top"><span className="pp-pay-wallet-mark">P</span><b>PPay Wallet · KES</b><button type="button" onClick={()=>setHide(v=>!v)}>{hide?"Show balance":"Hide balance"}</button></div>
          <span className="pp-pay-balance-label">Available balance</span>
          <div className="pp-pay-amount">{hide?"KES ••••••":"KES 14,850.00"}</div>
        </section>
        <section className="pp-card pp-pay-form-card">
          <div className="pp-pay-segments" role="tablist" aria-label="Wallet action">
            {(["Deposit","Withdraw","Send Money"] as Action[]).map(item=><button type="button" role="tab" aria-selected={action===item} key={item} className={action===item?"active":""} onClick={()=>choose(item)}>{item}</button>)}
          </div>
          <div className="pp-pay-form-heading"><h2>{action}</h2><p>{action==="Deposit"?"Add money from M-PESA to your PPay wallet.":action==="Withdraw"?"Withdraw money from your PPay wallet to M-PESA.":"Send money to another mobile number."}</p></div>
          <form className="pp-form" onSubmit={submit}>
            <div className="pp-field"><label htmlFor="ppay-phone">{phoneLabel}</label><div className="pp-pay-phone-input"><span>+254</span><input id="ppay-phone" className="pp-input" type="tel" inputMode="tel" placeholder="07XX XXX XXX" value={phone} onChange={e=>setPhone(e.target.value)} required /></div></div>
            <div className="pp-field"><label htmlFor="ppay-amount">Amount</label><div className="pp-pay-amount-input"><span>KES</span><input id="ppay-amount" className="pp-input amount" type="number" min="1" step="1" placeholder="0.00" value={amount} onChange={e=>setAmount(e.target.value)} required /></div></div>
            <div className="pp-pay-guidance"><span>ⓘ</span>{guidance}</div>
            <div className="pp-pay-quick-label">Quick amounts</div>
            <div className="pp-pay-quick-amounts">{quickAmounts.map(value=><button type="button" key={value} className={Number(amount)===value?"active":""} onClick={()=>setAmount(String(value))}>+{value.toLocaleString("en-KE")}</button>)}</div>
            <button className="pp-pay-submit" type="submit">{buttonLabel}</button>
          </form>
          {preview&&<div className="pp-pay-preview">
            <div className="pp-row"><h2>Review {action.toLowerCase()}</h2><span className="pp-pay-demo-tag">Demo</span></div>
            <div className="pp-pay-preview-line"><span>{action==="Deposit"?"From":"To"}</span><b>+254 {phone}</b></div>
            <div className="pp-pay-preview-line"><span>Amount</span><b>KES {formattedAmount}</b></div>
            <p>This is a simulated preview. Live M-PESA processing is not active yet.</p>
            <button type="button" onClick={()=>setPreview(false)}>Close</button>
          </div>}
        </section>
      </div>
      <aside className="pp-pay-right">
        <section className="pp-pay-transactions">
          <div className="pp-row"><h2>Recent transactions</h2><button type="button" onClick={()=>setNotice("These are sample transactions shown in demo mode.")}>See all</button></div>
          <div className="pp-card pp-pay-transaction-list">{transactions.map(tx=><div className="pp-pay-transaction" key={tx.reference}>
            <span className={"pp-pay-tx-icon "+tx.kind}>{tx.kind==="in"?"↓":"↗"}</span>
            <span className="pp-pay-tx-copy"><b>{tx.title}</b><small>{tx.detail} · Ref {tx.reference}</small></span>
            <b className={tx.kind==="in"?"positive":"negative"}>{tx.amount}</b>
          </div>)}</div>
        </section>
        <section className="pp-pay-recipients">
          <h2>Quick recipients</h2>
          <div className="pp-pay-recipient-list">{recipients.map(item=><button type="button" key={item.initials} onClick={()=>{setAction("Send Money");setPhone(item.initials==="KO"?"0712345678":item.initials==="JW"?"0722345678":"");setPreview(false);}}><span>{item.initials}</span><b>{item.name}</b></button>)}</div>
        </section>
      </aside>
    </div>
    {notice&&<div className="pp-toast">{notice}</div>}
  </div>;
}

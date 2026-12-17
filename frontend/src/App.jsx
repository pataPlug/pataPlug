import React, { useEffect, useMemo, useState } from "react";
import { getDemoOverview } from "./lib/api.js";
import {
  Activity, ArrowDownLeft, ArrowLeftRight, ArrowRight, ArrowUpRight, Bell,
  Bike, Bus, CalendarDays, CarFront, Check, ChevronDown, ChevronRight,
  CircleHelp, Clock3, Compass, CreditCard, Filter, Heart, Home, MapPin,
  Menu, Minus, Package, Plus, Search, Settings, ShieldCheck, ShoppingBag,
  ShoppingCart, SlidersHorizontal, Smartphone, Store, UserRound, Wallet,
  X, Zap
} from "lucide-react";

const money = n => "KSh " + Number(n).toLocaleString("en-KE");
const products = [
  {id:1,name:"Wireless headphones",category:"Electronics",price:3499,old:4200,rating:"4.8",image:"https://images.unsplash.com/photo-150 sound?auto=format&fit=crop&w=700&q=85".replace("150 sound","1505740420928-5e560c06d30e"),tag:"Popular"},
  {id:2,name:"Everyday sneakers",category:"Fashion",price:2850,old:3500,rating:"4.7",image:"https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=700&q=85",tag:"-18%"},
  {id:3,name:"Minimal wrist watch",category:"Accessories",price:4200,old:0,rating:"4.9",image:"https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=700&q=85",tag:"New"},
  {id:4,name:"Leather day bag",category:"Fashion",price:3100,old:3900,rating:"4.6",image:"https://images.unsplash.com/photo-1553062407-98eeb64c6a62?auto=format&fit=crop&w=700&q=85",tag:"Popular"},
  {id:5,name:"Portable speaker",category:"Electronics",price:2350,old:0,rating:"4.7",image:"https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=700&q=85",tag:""},
  {id:6,name:"Ceramic coffee set",category:"Home",price:1850,old:2200,rating:"4.8",image:"https://images.unsplash.com/photo-1514228742587-6b1558fcca3d?auto=format&fit=crop&w=700&q=85",tag:""}
];
const rides = [
  {id:"economy",name:"Pata Economy",detail:"Affordable everyday rides",time:"4 min",price:320,icon:CarFront},
  {id:"comfort",name:"Pata Comfort",detail:"More space, extra comfort",time:"6 min",price:480,icon:CarFront},
  {id:"boda",name:"Pata Boda",detail:"Quick trips through town",time:"3 min",price:140,icon:Bike},
  {id:"van",name:"Pata XL",detail:"Room for groups and luggage",time:"8 min",price:720,icon:Bus}
];
const initialTransactions = [
  {id:"PT-20481",title:"Payment to Green Basket",type:"Payment",service:"PPay",date:"Today · 10:42 AM",amount:-1250,status:"Completed"},
  {id:"PT-20476",title:"Money received",type:"Received",service:"PPay",date:"Today · 9:18 AM",amount:3500,status:"Completed"},
  {id:"PM-10832",title:"Wireless headphones",type:"Shopping",service:"PMart",date:"Yesterday · 4:26 PM",amount:-3499,status:"Processing"},
  {id:"MV-07319",title:"Ride to Town Centre",type:"Ride",service:"PMove",date:"Yesterday · 8:05 AM",amount:-320,status:"Completed"},
  {id:"PT-20412",title:"Airtime purchase",type:"Payment",service:"PPay",date:"12 Dec · 2:14 PM",amount:-500,status:"Completed"}
];

function App(){
  const [page,setPage]=useState("Home");
  const [mobileMenu,setMobileMenu]=useState(false);
  const [search,setSearch]=useState("");
  const [cart,setCart]=useState([]);
  const [transactions,setTransactions]=useState(initialTransactions);
  useEffect(() => { let active = true; getDemoOverview().then(data => { if (active && Array.isArray(data?.transactions)) setTransactions(data.transactions); }).catch(() => {}); return () => { active = false; }; }, []);
  const [filter,setFilter]=useState("All");
  const [modal,setModal]=useState(null);
  const [notice,setNotice]=useState("");
  const [amount,setAmount]=useState("");
  const [recipient,setRecipient]=useState("");
  const [ride,setRide]=useState("economy");
  const [pickup,setPickup]=useState("Current location · Kerugoya");
  const [destination,setDestination]=useState("");
  const [category,setCategory]=useState("All");
  const [showBalance,setShowBalance]=useState(true);
  const [saved,setSaved]=useState([]);
  const [demoOrders,setDemoOrders]=useState([]);
  const [tab,setTab]=useState("Overview");

  const cartCount=cart.reduce((s,x)=>s+x.qty,0);
  const cartTotal=cart.reduce((s,x)=>s+x.price*x.qty,0);
  const notify=(s)=>{setNotice(s);window.clearTimeout(window.__pt);window.__pt=window.setTimeout(()=>setNotice(""),2800)};
  const go=(p)=>{setPage(p);setSearch("");setMobileMenu(false);setTab("Overview");window.scrollTo({top:0,behavior:"smooth"})};
  const addCart=(p)=>{setCart(old=>old.some(x=>x.id===p.id)?old.map(x=>x.id===p.id?{...x,qty:x.qty+1}:x):[...old,{...p,qty:1}]);notify(p.name+" added to basket")};
  const changeQty=(id,delta)=>setCart(old=>old.map(x=>x.id===id?{...x,qty:x.qty+delta}:x).filter(x=>x.qty>0));
  const completeDemo=(title,service,amt)=>{const tx={id:"DEMO-"+Date.now().toString().slice(-6),title,type:service==="PMart"?"Shopping":service==="PMove"?"Ride":"Payment",service,date:"Just now",amount:-Number(amt),status:"Demo"};setTransactions(old=>[tx,...old]);setModal(null);setAmount("");setRecipient("");notify("Demo action completed — no real money was moved")};
  const filteredProducts=products.filter(p=>(category==="All"||p.category===category)&&p.name.toLowerCase().includes(search.toLowerCase()));
  const visibleTransactions=transactions.filter(t=>(filter==="All"||t.service===filter)&&((t.title+" "+t.id).toLowerCase().includes(search.toLowerCase())));
  const nav=[["Home",Home],["Explore",Compass],["PPay",Wallet],["PMart",ShoppingBag],["PMove",CarFront],["Activity",Activity],["Account",UserRound]];
  const title=page==="Home"?"Good afternoon":page;
  const Icon=({name,...props})=>{const C=name;return <C {...props}/>};

  const Header=()=> <header className="topbar">
    <button className="mobile-menu icon-btn" onClick={()=>setMobileMenu(!mobileMenu)} aria-label="Menu"><Menu size={20}/></button>
    <button className="brand" onClick={()=>go("Home")}><span className="brand-mark">P</span><span>PataPlug</span></button>
    <div className="top-search"><Search size={17}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Search products, services and more"/><kbd>⌘ K</kbd></div>
    <div className="top-actions">
      <button className="icon-btn" aria-label="Notifications" onClick={()=>notify("You're all caught up")}><Bell size={19}/><i/></button>
      <button className="icon-btn cart-top" aria-label="Basket" onClick={()=>go("Basket")}><ShoppingCart size={19}/>{cartCount>0&&<b>{cartCount}</b>}</button>
      <button className="profile-chip" onClick={()=>go("Account")}><span className="avatar">MW</span><span>Michael</span><ChevronDown size={14}/></button>
    </div>
  </header>;

  const Sidebar=()=> <aside className={"sidebar "+(mobileMenu?"sidebar-open":"")}>
    <div className="side-label">WORKSPACE</div>
    {nav.map(([n,I])=><button key={n} className={"nav-item "+(page===n?"active":"")} onClick={()=>go(n)}><I size={18}/><span>{n}</span>{n==="PMart"&&cartCount>0&&<em>{cartCount}</em>}</button>)}
    <div className="side-divider"/>
    <div className="side-label">YOUR ACCOUNT</div>
    <button className={"nav-item "+(page==="Settings"?"active":"")} onClick={()=>go("Settings")}><Settings size={18}/><span>Settings</span></button>
    <button className="nav-item" onClick={()=>setModal({kind:"help"})}><CircleHelp size={18}/><span>Help & support</span></button>
    <div className="sidebar-bottom"><div className="demo-note"><span className="demo-dot"/>Demo workspace</div><small>Preview environment · Kenya</small></div>
  </aside>;

  const BottomNav=()=> <nav className="bottom-nav">{[["Home",Home],["Explore",Compass],["PPay",Wallet],["Activity",Activity],["Account",UserRound]].map(([n,I])=><button key={n} onClick={()=>go(n)} className={page===n?"selected":""}><I size={20}/><span>{n}</span></button>)}</nav>;
  const SectionTitle=({eyebrow,children,action, onAction})=><div className="section-title"><div>{eyebrow&&<div className="eyebrow">{eyebrow}</div>}<h2>{children}</h2></div>{action&&<button className="text-link" onClick={onAction}>{action}<ArrowRight size={15}/></button>}</div>;
  const ServiceCard=({name,desc,icon: I,tint,onClick})=><button className="service-card" onClick={onClick}><span className={"service-icon "+tint}><I size={21}/></span><span className="service-copy"><b>{name}</b><small>{desc}</small></span><ChevronRight size={16} className="service-arrow"/></button>;
  const TransactionRow=({t})=><div className="transaction-row"><span className={"transaction-icon "+(t.amount>0?"incoming":"")} >{t.amount>0?<ArrowDownLeft size={18}/>:t.service==="PMart"?<ShoppingBag size={18}/>:t.service==="PMove"?<CarFront size={18}/>:<ArrowUpRight size={18}/>}</span><div className="transaction-main"><b>{t.title}</b><small>{t.date} · {t.service}</small></div><div className="transaction-value"><b className={t.amount>0?"positive":""}>{t.amount>0?"+":"−"}{money(Math.abs(t.amount))}</b><small className={"status "+t.status.toLowerCase()}>{t.status}</small></div></div>;
  const ProductCard=({p})=><article className="product-card"><div className="product-photo"><img src={p.image} alt={p.name}/>{p.tag&&<span className="product-tag">{p.tag}</span>}<button className={"heart-btn "+(saved.includes(p.id)?"saved":"")} onClick={()=>setSaved(s=>s.includes(p.id)?s.filter(x=>x!==p.id):[...s,p.id])}><Heart size={16} fill={saved.includes(p.id)?"currentColor":"none"}/></button></div><div className="product-info"><small>{p.category}</small><b>{p.name}</b><div className="product-bottom"><strong>{money(p.price)}</strong><button className="add-btn" onClick={()=>addCart(p)}><Plus size={16}/></button></div></div></article>;

  const HomePage=()=> <><div className="welcome-row"><div><div className="eyebrow">THURSDAY, 17 DECEMBER</div><h1>Good afternoon, Michael</h1><p>Everything you need, all in one place.</p></div><button className="location-pill" onClick={()=>notify("Location set to Kerugoya, Kenya")}><MapPin size={15}/> Kerugoya, Kenya <ChevronDown size={14}/></button></div>
    <div className="home-grid"><div className="home-main">
      <div className="balance-card"><div className="balance-top"><span><Wallet size={16}/> PPay balance</span><button onClick={()=>setShowBalance(!showBalance)}>{showBalance?"Hide":"Show"}</button></div><div className="balance-amount">{showBalance?money(24850):"••••••••"}</div><div className="balance-bottom"><span>Available balance <b>· Demo data</b></span><button onClick={()=>go("PPay")}>View wallet <ArrowRight size={14}/></button></div><div className="balance-watermark"><Wallet size={105}/></div></div>
      <div className="quick-actions"><button onClick={()=>setModal({kind:"send"})}><span><ArrowUpRight size={19}/></span>Send money</button><button onClick={()=>setModal({kind:"receive"})}><span><ArrowDownLeft size={19}/></span>Receive</button><button onClick={()=>setModal({kind:"pay"})}><span><Zap size={19}/></span>Pay bill</button><button onClick={()=>go("Basket")}><span><ShoppingBag size={19}/></span>Basket</button></div>
      <SectionTitle action="View all" onAction={()=>go("Activity")}>Recent activity</SectionTitle><div className="panel transaction-panel">{transactions.slice(0,4).map(t=><TransactionRow key={t.id} t={t}/>)}</div>
    </div><div className="home-aside"><SectionTitle>Services</SectionTitle><div className="service-list"><ServiceCard name="PPay" desc="Payments & transfers" icon={Wallet} tint="green" onClick={()=>go("PPay")}/><ServiceCard name="PMart" desc="Shop everyday essentials" icon={ShoppingBag} tint="peach" onClick={()=>go("PMart")}/><ServiceCard name="PMove" desc="Find your next ride" icon={CarFront} tint="blue" onClick={()=>go("PMove")}/></div>
      <div className="promo-card"><div className="promo-icon"><Package size={19}/></div><b>Your everyday, connected.</b><p>Discover more ways to get things done with PataPlug.</p><button onClick={()=>go("Explore")}>Explore services <ArrowRight size={14}/></button></div>
    </div></div>
    <SectionTitle action="Browse all" onAction={()=>go("PMart")}>Popular in PMart</SectionTitle><div className="product-grid home-products">{products.slice(0,4).map(p=><ProductCard key={p.id} p={p}/>)}</div>
  </>;

  const PPayPage=()=> <><div className="page-heading"><div><div className="eyebrow">MONEY, MADE SIMPLE</div><h1>PPay</h1><p>Manage your money and everyday payments.</p></div><span className="demo-pill"><i/> Demo account</span></div>
    <div className="pay-layout"><div className="pay-main"><div className="balance-card pay-balance"><div className="balance-top"><span><Wallet size={16}/> Total wallet balance</span><button onClick={()=>setShowBalance(!showBalance)}>{showBalance?"Hide balance":"Show balance"}</button></div><div className="balance-amount">{showBalance?money(24850):"••••••••"}</div><div className="balance-bottom"><span>Kenyan Shilling · KES</span><span>Updated just now</span></div></div>
      <div className="pay-actions"><button onClick={()=>setModal({kind:"send"})}><span><ArrowUpRight/></span><b>Send money</b><small>To a phone or contact</small></button><button onClick={()=>setModal({kind:"receive"})}><span><ArrowDownLeft/></span><b>Receive money</b><small>Share payment details</small></button><button onClick={()=>setModal({kind:"pay"})}><span><Zap/></span><b>Pay a bill</b><small>Utilities and merchants</small></button><button onClick={()=>setModal({kind:"topup"})}><span><Plus/></span><b>Top up</b><small>Add to your wallet</small></button></div>
      <SectionTitle action="Full history" onAction={()=>go("Activity")}>Recent transactions</SectionTitle><div className="panel transaction-panel">{transactions.filter(t=>t.service==="PPay").slice(0,5).map(t=><TransactionRow key={t.id} t={t}/>)}</div>
    </div><div className="pay-side"><div className="panel payment-method"><SectionTitle>Payment methods</SectionTitle><div className="method-row"><span className="method-icon"><Smartphone size={19}/></span><div><b>M-Pesa</b><small>+254 7•• ••• 482</small></div><span className="default-label">Default</span></div><div className="method-row"><span className="method-icon"><CreditCard size={19}/></span><div><b>Bank card</b><small>Not connected</small></div><button className="mini-link" onClick={()=>notify("Card setup is not available in demo mode")}>Add</button></div></div><div className="security-card"><ShieldCheck size={22}/><b>Your money, your control</b><p>Payment previews in this demo never move real funds.</p></div></div></div>
  </>;

  const PMartPage=()=> <><div className="page-heading"><div><div className="eyebrow">DISCOVER SOMETHING GOOD</div><h1>PMart</h1><p>Find the things you need, all in one place.</p></div><button className="outline-btn" onClick={()=>go("Basket")}><ShoppingCart size={17}/> Basket <span className="count">{cartCount}</span></button></div>
    <div className="mart-banner"><div><span className="banner-kicker">THE EVERYDAY EDIT</span><h2>Good finds.<br/>Better everyday.</h2><p>Explore products from local sellers.</p><button onClick={()=>document.getElementById("mart-products")?.scrollIntoView({behavior:"smooth"})}>Shop collection <ArrowRight size={15}/></button></div><img src="https://images.unsplash.com/photo-1490312278390-ab64016e0aa9?auto=format&fit=crop&w=900&q=85" alt="Curated everyday products"/></div>
    <div className="category-bar">{["All","Electronics","Fashion","Accessories","Home"].map(c=><button key={c} onClick={()=>setCategory(c)} className={category===c?"chosen":""}>{c}</button>)}</div>
    <SectionTitle>{category==="All"?"Popular products":category}</SectionTitle><div id="mart-products" className="product-grid">{filteredProducts.map(p=><ProductCard key={p.id} p={p}/>)}</div>{filteredProducts.length===0&&<div className="empty-state">No products match your search.</div>}
  </>;

  const PMovePage=()=> <><div className="page-heading"><div><div className="eyebrow">GET THERE WITH PATA</div><h1>PMove</h1><p>Choose a ride that works for your journey.</p></div><span className="demo-pill"><i/> Demo booking</span></div>
    <div className="move-layout"><div className="move-map"><div className="map-grid"></div><div className="map-road road-a"></div><div className="map-road road-b"></div><div className="map-road road-c"></div><div className="map-label label-a">Kerugoya Town</div><div className="map-label label-b">Kutus Road</div><div className="map-pin pickup-pin"><MapPin size={20} fill="currentColor"/></div><div className="map-pin destination-pin"><MapPin size={20} fill="currentColor"/></div><div className="map-location-card"><span className="live-dot"/> Map preview · Kerugoya</div><div className="map-attribution">Illustrative map · Demo mode</div></div>
    <div className="move-booking"><div className="booking-head"><div><b>Where are you going?</b><small>Set your pickup and destination</small></div><span className="round-icon"><MapPin size={18}/></span></div><label className="field-label">PICKUP LOCATION</label><div className="location-input"><span className="pin-dot"/><input value={pickup} onChange={e=>setPickup(e.target.value)}/></div><label className="field-label">DESTINATION</label><div className="location-input"><span className="pin-ring"/><input value={destination} onChange={e=>setDestination(e.target.value)} placeholder="Enter destination"/></div><div className="ride-heading"><b>Choose your ride</b><small>Estimated fares</small></div><div className="ride-options">{rides.map(r=>{const I=r.icon;return <button key={r.id} className={"ride-option "+(ride===r.id?"ride-selected":"")} onClick={()=>setRide(r.id)}><span className="ride-icon"><I size={23}/></span><span className="ride-detail"><b>{r.name}</b><small>{r.detail}</small></span><span className="ride-fare"><b>{money(r.price)}</b><small>{r.time} away</small></span>{ride===r.id&&<Check size={16} className="ride-check"/>}</button>})}</div><button className="primary-btn full-btn" onClick={()=>destination.trim()?setModal({kind:"ride"}):notify("Enter your destination first")}>Review ride <ArrowRight size={16}/></button><small className="fine-print">Fares are sample estimates and no driver will be dispatched.</small></div></div>
  </>;

  const ExplorePage=()=> <><div className="page-heading"><div><div className="eyebrow">ONE PLATFORM, MANY POSSIBILITIES</div><h1>Explore PataPlug</h1><p>Discover services available in one connected place.</p></div></div><div className="explore-grid"><button className="explore-tile" onClick={()=>go("PPay")}><span className="service-icon green"><Wallet/></span><b>PPay</b><p>Send money, receive payments and manage everyday transactions.</p><span className="tile-link">Explore PPay <ArrowRight size={15}/></span></button><button className="explore-tile" onClick={()=>go("PMart")}><span className="service-icon peach"><ShoppingBag/></span><b>PMart</b><p>Browse products, discover local sellers and manage your basket.</p><span className="tile-link">Explore PMart <ArrowRight size={15}/></span></button><button className="explore-tile" onClick={()=>go("PMove")}><span className="service-icon blue"><CarFront/></span><b>PMove</b><p>Choose a ride and review your trip details before booking.</p><span className="tile-link">Explore PMove <ArrowRight size={15}/></span></button></div><div className="coming-panel"><div><div className="eyebrow">COMING AS THE PLATFORM GROWS</div><h2>More everyday services, connected.</h2><p>Additional services will join the same PataPlug experience.</p></div><div className="coming-chips"><span><Package size={15}/> PSend</span><span><Store size={15}/> PFood</span><span><Zap size={15}/> More services</span></div></div></>;

  const ActivityPage=()=> <><div className="page-heading"><div><div className="eyebrow">YOUR PATAPlUG RECORD</div><h1>Activity</h1><p>Keep track of payments, orders and rides in one place.</p></div><button className="outline-btn" onClick={()=>setFilter("All")}><SlidersHorizontal size={16}/> Reset filters</button></div><div className="activity-tools"><div className="filter-pills">{["All","PPay","PMart","PMove"].map(f=><button key={f} onClick={()=>setFilter(f)} className={filter===f?"chosen":""}>{f}</button>)}</div><div className="activity-search"><Search size={16}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Find an activity"/></div></div><div className="panel transaction-panel activity-list">{visibleTransactions.map(t=><TransactionRow key={t.id} t={t}/>)}</div>{visibleTransactions.length===0&&<div className="empty-state">No activity found for this filter.</div>}</>;

  const BasketPage=()=> <><div className="page-heading"><div><div className="eyebrow">YOUR PMART SELECTION</div><h1>Your basket</h1><p>{cartCount} {cartCount===1?"item":"items"} ready for review.</p></div><button className="text-link" onClick={()=>go("PMart")}>Continue shopping <ArrowRight size={15}/></button></div>{cart.length===0?<div className="empty-basket"><span><ShoppingBag size={30}/></span><h2>Your basket is empty</h2><p>Browse PMart and add something you like.</p><button className="primary-btn" onClick={()=>go("PMart")}>Explore PMart</button></div>:<div className="basket-layout"><div className="panel basket-items">{cart.map(p=><div className="basket-row" key={p.id}><img src={p.image} alt={p.name}/><div className="basket-product"><b>{p.name}</b><small>{p.category}</small><strong>{money(p.price)}</strong></div><div className="quantity"><button onClick={()=>changeQty(p.id,-1)}><Minus size={14}/></button><b>{p.qty}</b><button onClick={()=>changeQty(p.id,1)}><Plus size={14}/></button></div></div>)}</div><div className="panel order-summary"><b>Order summary</b><div><span>Subtotal</span><b>{money(cartTotal)}</b></div><div><span>Delivery</span><span>Calculated later</span></div><div className="summary-total"><span>Total</span><strong>{money(cartTotal)}</strong></div><button className="primary-btn full-btn" onClick={()=>setModal({kind:"checkout"})}>Continue to checkout <ArrowRight size={16}/></button><small>Demo checkout · No real order will be placed.</small></div></div>}</>;

  const AccountPage=()=> <><div className="page-heading"><div><div className="eyebrow">YOUR PROFILE</div><h1>Account</h1><p>Manage your PataPlug preferences.</p></div></div><div className="account-layout"><div className="panel account-profile"><div className="large-avatar">MW</div><div><h2>Michael Wachira</h2><p>Demo customer account</p><span className="demo-pill"><i/> Preview profile</span></div></div><div className="panel account-links">{[[UserRound,"Personal details","Your profile information"],[CreditCard,"Payment methods","Manage your preferred payment options"],[MapPin,"Saved locations","Home, work and other places"],[Heart,"Saved items","Products you have saved"],[ShieldCheck,"Privacy & security","Review your account preferences"],[CircleHelp,"Help & support","Find answers and get assistance"]].map(([I,t,d])=><button key={t} onClick={()=>notify(t+" will be available in the connected account experience")}><I size={19}/><span><b>{t}</b><small>{d}</small></span><ChevronRight size={17}/></button>)}</div></div></>;

  const SettingsPage=()=> <><div className="page-heading"><div><div className="eyebrow">PREFERENCES</div><h1>Settings</h1><p>Application preferences for this demo.</p></div></div><div className="panel settings-list"><div><span><b>Appearance</b><small>Light theme is active</small></span><span className="setting-value">Light</span></div><div><span><b>Region</b><small>Currency and regional formatting</small></span><span className="setting-value">Kenya · KES</span></div><div><span><b>Demo data</b><small>Sample account and transactions</small></span><span className="demo-pill"><i/> Enabled</span></div><div><span><b>Notifications</b><small>Preview notifications</small></span><button className="outline-btn small" onClick={()=>notify("Notifications are enabled for this preview")}>Test notification</button></div></div></>;

  const Modal=()=>{if(!modal)return null;const close=()=>setModal(null);const selectedRide=rides.find(r=>r.id===ride);return <div className="modal-backdrop" onMouseDown={e=>e.target===e.currentTarget&&close()}><div className="modal"><div className="modal-head"><div><div className="eyebrow">PATAPLUG · DEMO</div><h2>{modal.kind==="send"?"Send money":modal.kind==="receive"?"Receive money":modal.kind==="pay"?"Pay a bill":modal.kind==="topup"?"Top up wallet":modal.kind==="ride"?"Review your ride":modal.kind==="checkout"?"Review your order":modal.kind==="help"?"Help & support":"PataPlug"}</h2></div><button className="icon-btn" onClick={close}><X size={19}/></button></div>
    {["send","pay","topup"].includes(modal.kind)&&<><label className="field-label">{modal.kind==="send"?"PHONE NUMBER OR CONTACT":modal.kind==="pay"?"BILL OR BUSINESS NAME":"TOP-UP AMOUNT"}</label><input className="modal-input" value={recipient} onChange={e=>setRecipient(e.target.value)} placeholder={modal.kind==="send"?"+254 7XX XXX XXX":modal.kind==="pay"?"Enter business or bill name":"M-Pesa or card (demo)"}/><label className="field-label">AMOUNT (KES)</label><input className="modal-input" type="number" min="1" value={amount} onChange={e=>setAmount(e.target.value)} placeholder="e.g. 1,000"/><div className="modal-hint"><ShieldCheck size={16}/> This is a preview. No real payment will be made.</div><button className="primary-btn full-btn" disabled={!amount||Number(amount)<=0||(modal.kind!=="topup"&&!recipient.trim())} onClick={()=>completeDemo(modal.kind==="send"?"Demo money transfer":modal.kind==="pay"?"Demo bill payment":"Demo wallet top-up","PPay",amount)}>Review demo action <ArrowRight size={16}/></button></>}
    {modal.kind==="receive"&&<div className="receive-box"><span className="receive-symbol"><ArrowDownLeft size={25}/></span><h3>Receive with PPay</h3><p>Share your demo payment details with someone.</p><div className="detail-copy"><span>Demo PPay number</span><b>254700000000</b><button onClick={()=>{navigator.clipboard?.writeText("254700000000");notify("Demo number copied")}}>Copy</button></div><div className="modal-hint">This number is fictional and cannot receive real money.</div><button className="primary-btn full-btn" onClick={close}>Done</button></div>}
    {modal.kind==="ride"&&<div className="ride-review"><div className="route-summary"><span className="pin-dot"/><div><small>Pickup</small><b>{pickup}</b></div></div><div className="route-summary"><span className="pin-ring"/><div><small>Destination</small><b>{destination}</b></div></div><div className="review-total"><span>{selectedRide.name} · {selectedRide.time} away</span><b>{money(selectedRide.price)}</b></div><div className="modal-hint">This is a sample booking review. No driver will be contacted.</div><button className="primary-btn full-btn" onClick={()=>completeDemo("Demo ride · "+destination,"PMove",selectedRide.price)}>Confirm demo ride <ArrowRight size={16}/></button></div>}
    {modal.kind==="checkout"&&<div className="ride-review"><div className="review-total"><span>{cartCount} items</span><b>{money(cartTotal)}</b></div><div className="modal-hint">Demo checkout only. No seller, delivery partner or payment provider will be contacted.</div><button className="primary-btn full-btn" onClick={()=>{setDemoOrders(o=>[{id:"ORD-"+Date.now().toString().slice(-5),total:cartTotal},...o]);completeDemo("Demo PMart order","PMart",cartTotal);setCart([])}}>Place demo order <ArrowRight size={16}/></button></div>}
    {modal.kind==="help"&&<div className="help-content"><p>You're exploring the PataPlug demo workspace.</p><p>All balances, transactions, products and ride fares are sample information. Payment and booking actions are simulated locally in this browser.</p><button className="primary-btn full-btn" onClick={close}>Got it</button></div>}
  </div></div>};

  const pageMap={Home:<HomePage/>,PPay:<PPayPage/>,PMart:<PMartPage/>,PMove:<PMovePage/>,Explore:<ExplorePage/>,Activity:<ActivityPage/>,Basket:<BasketPage/>,Account:<AccountPage/>,Settings:<SettingsPage/>};
  return <div className="app-shell"><Header/><div className="app-body"><Sidebar/><main className="main-content"><div className="content-wrap">{pageMap[page]||<HomePage/>}<footer className="footer"><span>© 2026 PataPlug</span><span>One platform. Everyday possibilities.</span><span className="footer-demo"><i/> Demo environment</span></footer></div></main></div><BottomNav/><Modal/>{notice&&<div className="toast"><Check size={17}/>{notice}</div>}</div>;
}
export default App;
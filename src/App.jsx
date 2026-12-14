import { useMemo, useState } from 'react'
import {
  Search, Bell, MapPin, ChevronDown, ArrowUpRight, ArrowRight, Sparkles,
  CarFront, Utensils, Package, ShoppingBag, Wallet, Wrench, BedDouble,
  CalendarCheck, MessageCircle, Ticket, House, BriefcaseBusiness, GraduationCap,
  Plane, HeartPulse, Clock3, CircleHelp, Settings, UserRound, Home, Compass,
  ReceiptText, Menu, X, Mic, Send, Plus, ShieldCheck, Zap, Star, MapPinned,
  TrendingUp, CreditCard, ChevronRight, SlidersHorizontal, Check, Bot,
  Bike, Truck, Building2, Coffee, Phone, CircleDollarSign
} from 'lucide-react'

const services = [
  { id:'pdrive', name:'PDrive', desc:'Rides, boda bodas & car hire', detail:'Move around with trusted drivers and flexible ride options.', icon:CarFront, tint:'mint', tags:['Taxi','Boda boda','Tuk-tuk','Car hire'] },
  { id:'pfood', name:'PFood', desc:'Restaurants & food delivery', detail:'Discover local restaurants, browse menus and get meals delivered.', icon:Utensils, tint:'peach', tags:['Restaurants','Fast food','Groceries'] },
  { id:'psend', name:'PSend', desc:'Parcel delivery & courier', detail:'Send packages, documents and parcels with live delivery updates.', icon:Package, tint:'lavender', tags:['Same-day','Courier','Track parcel'] },
  { id:'pmart', name:'PMart', desc:'Shop from local sellers', detail:'Shop everyday essentials and discover trusted local stores.', icon:ShoppingBag, tint:'lemon', tags:['Electronics','Fashion','Home'] },
  { id:'ppay', name:'PPay', desc:'Payments & money transfers', detail:'Manage payments, deposits and transfers from one secure wallet.', icon:Wallet, tint:'mint', tags:['Wallet','Send money','Pay bills'] },
  { id:'pfix', name:'PFix', desc:'Find repair professionals', detail:'Book reliable plumbers, electricians, mechanics and technicians.', icon:Wrench, tint:'peach', tags:['Plumbing','Electrical','Mechanics'] },
  { id:'pstay', name:'PStay', desc:'Hotels & accommodation', detail:'Find and book hotels, apartments and places to stay.', icon:BedDouble, tint:'lavender', tags:['Hotels','Apartments','Guest houses'] },
  { id:'pbook', name:'PBook', desc:'Appointments & professionals', detail:'Schedule appointments with professionals and service providers.', icon:CalendarCheck, tint:'lemon', tags:['Beauty','Consultation','Wellness'] },
  { id:'pchat', name:'PChat', desc:'Messages, voice & video', detail:'Connect with people and businesses through secure conversations.', icon:MessageCircle, tint:'mint', tags:['Messages','Voice calls','Video calls'] },
  { id:'pevents', name:'PEvents', desc:'Discover events & tickets', detail:'Find events, reserve tickets and keep your plans organised.', icon:Ticket, tint:'peach', tags:['Concerts','Conferences','Sports'] },
  { id:'phome', name:'PHome', desc:'Property listings & management', detail:'Explore homes, rentals and property services.', icon:House, tint:'lavender', tags:['Rentals','Buy property','Property services'] },
  { id:'pwork', name:'PWork', desc:'Jobs, gigs & opportunities', detail:'Discover employment, freelance gigs and local work opportunities.', icon:BriefcaseBusiness, tint:'lemon', tags:['Full-time','Part-time','Freelance'] },
  { id:'plearn', name:'PLearn', desc:'Courses, tutors & learning', detail:'Build skills with courses, tutors and learning resources.', icon:GraduationCap, tint:'mint', tags:['Courses','Tutors','Skills'] },
  { id:'ptravel', name:'PTravel', desc:'Trips & travel bookings', detail:'Plan trips, explore destinations and organise travel bookings.', icon:Plane, tint:'peach', tags:['Destinations','Transport','Experiences'] },
  { id:'phealth', name:'PHealth', desc:'Healthcare & appointments', detail:'Find healthcare providers and request appointments.', icon:HeartPulse, tint:'lavender', tags:['Clinics','Doctors','Pharmacies'] },
  { id:'nenva', name:'Nenva AI', desc:'Your intelligent PataPlug assistant', detail:'Ask Nenva to discover services, compare options and help complete tasks.', icon:Sparkles, tint:'nenva', tags:['Discover','Plan','Get things done'] },
]

const navItems = [
  { id:'home', label:'Home', icon:Home },
  { id:'explore', label:'Explore', icon:Compass },
  { id:'nenva', label:'Nenva', icon:Sparkles },
  { id:'activity', label:'Activity', icon:ReceiptText },
  { id:'wallet', label:'PPay', icon:Wallet },
]
const activities = [
  { icon:Utensils, title:'Food order', sub:'Order history will appear here', amount:'—', status:'Ready when you are', tint:'peach' },
  { icon:CarFront, title:'Ride booking', sub:'Your recent trips', amount:'—', status:'No recent rides', tint:'mint' },
  { icon:Package, title:'Parcel delivery', sub:'Track your deliveries', amount:'—', status:'No active parcels', tint:'lavender' },
]

function Brand({ small=false }) {
  return <div className={`brand ${small?'brand-small':''}`}>
    <div className="brand-mark"><span className="mark-p">P</span><span className="mark-orbit" /></div>
    <span className="brand-word">Pata<span>Plug</span></span>
  </div>
}

function ServiceCard({ service, onClick }) {
  const Icon = service.icon
  return <button className="service-card" onClick={() => onClick(service)}>
    <span className={`service-icon ${service.tint}`}><Icon size={21} strokeWidth={2.1}/></span>
    <span className="service-name">{service.name}</span>
    <span className="service-desc">{service.desc}</span>
    <ArrowUpRight className="service-arrow" size={15}/>
  </button>
}

function App() {
  const [active, setActive] = useState('home')
  const [query, setQuery] = useState('')
  const [showAll, setShowAll] = useState(false)
  const [selected, setSelected] = useState(null)
  const [nenvaOpen, setNenvaOpen] = useState(false)
  const [prompt, setPrompt] = useState('')
  const [messages, setMessages] = useState([{ role:'assistant', text:'Hi! I’m Nenva. Tell me what you need and I’ll help you find the right PataPlug service.' }])
  const [location, setLocation] = useState('Nairobi, Kenya')
  const [noticeOpen, setNoticeOpen] = useState(false)
  const [profileOpen, setProfileOpen] = useState(false)

  const filtered = useMemo(() => services.filter(s => (s.name+' '+s.desc+' '+s.tags.join(' ')).toLowerCase().includes(query.toLowerCase())), [query])
  const openService = (service) => {
    if (service.id === 'nenva') { setNenvaOpen(true); return }
    if (service.id === 'ppay') { setActive('wallet'); return }
    setSelected(service)
  }
  const sendPrompt = (value=prompt) => {
    const clean = value.trim()
    if (!clean) return
    setMessages(prev => [...prev, {role:'user', text:clean}, {role:'assistant', text:`I can help you with that. I’ll start by exploring the relevant PataPlug services. Choose a service below to continue, and review all details before confirming a booking or payment.`}])
    setPrompt('')
    setNenvaOpen(true)
  }

  const renderHome = () => <div className="page-content">
    <section className="welcome-row">
      <div><p className="eyebrow">MONDAY, 14 DECEMBER 2026</p><h1>Good morning <span className="wave">✦</span></h1><p className="muted">What would you like to get done today?</p></div>
      <button className="location-pill" onClick={() => setLocation(location==='Nairobi, Kenya'?'Kerugoya, Kenya':'Nairobi, Kenya')}><MapPin size={15}/>{location}<ChevronDown size={14}/></button>
    </section>
    <section className="search-panel">
      <div className="search-box"><Search size={19}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search rides, food, shops, services and more..."/><kbd>⌘ K</kbd></div>
      <button className="filter-btn" onClick={()=>setShowAll(v=>!v)}><SlidersHorizontal size={17}/><span>Filters</span></button>
    </section>
    <section className="hero-grid">
      <div className="hero-card">
        <div className="hero-glow glow-one"/><div className="hero-glow glow-two"/>
        <div className="hero-copy"><span className="hero-tag"><Sparkles size={13}/> YOUR EVERYDAY SUPER APP</span><h2>One app.<br/><em>Endless possibilities.</em></h2><p>From getting around to getting things done, find what you need on PataPlug.</p><button className="hero-button" onClick={()=>setActive('explore')}>Explore PataPlug <ArrowRight size={16}/></button></div>
        <div className="hero-art"><div className="orbit orbit-a"/><div className="orbit orbit-b"/><div className="hero-logo"><Brand small/></div><div className="float-chip chip-car"><CarFront size={19}/></div><div className="float-chip chip-food"><Utensils size={18}/></div><div className="float-chip chip-pay"><Wallet size={18}/></div><div className="float-chip chip-ai"><Sparkles size={18}/></div></div>
      </div>
      <div className="nenva-card">
        <div className="nenva-top"><span className="nenva-orb"><Sparkles size={19}/></span><span className="online-dot"/> NENVA AI</div>
        <h3>Need a hand?<br/>Just ask Nenva.</h3><p>Your intelligent assistant for discovering services and getting things done.</p>
        <button className="nenva-ask" onClick={()=>setNenvaOpen(true)}>Ask Nenva <ArrowUpRight size={15}/></button>
        <div className="nenva-stars">✦ <span>✧</span> ✦</div>
      </div>
    </section>
    <section className="section-block">
      <div className="section-heading"><div><p className="eyebrow">MADE FOR EVERYDAY LIFE</p><h2>Explore services</h2></div><button className="text-button" onClick={()=>{setActive('explore');setQuery('')}}>View all services <ArrowRight size={15}/></button></div>
      <div className="service-grid">{(query?filtered:(showAll?services:services.slice(0,8))).map(s=><ServiceCard key={s.id} service={s} onClick={openService}/>)}</div>
      {query && filtered.length===0 && <div className="empty-state">No services found for “{query}”. Try another search.</div>}
      {!query && !showAll && <button className="show-all-mobile" onClick={()=>setShowAll(true)}>See all 16 services <ArrowRight size={15}/></button>}
    </section>
    <section className="lower-grid">
      <div className="panel quick-panel"><div className="section-heading compact"><div><p className="eyebrow">SHORTCUTS</p><h2>Quick actions</h2></div></div><div className="quick-actions">
        <button onClick={()=>openService(services[0])}><span className="quick-icon mint"><CarFront/></span><span><b>Book a ride</b><small>Get there faster</small></span><ChevronRight/></button>
        <button onClick={()=>openService(services[1])}><span className="quick-icon peach"><Utensils/></span><span><b>Order food</b><small>Meals at your door</small></span><ChevronRight/></button>
        <button onClick={()=>setActive('wallet')}><span className="quick-icon lemon"><Wallet/></span><span><b>Open PPay</b><small>Manage payments</small></span><ChevronRight/></button>
      </div></div>
      <div className="panel activity-panel"><div className="section-heading compact"><div><p className="eyebrow">YOUR PATAPlUG</p><h2>Recent activity</h2></div><button className="text-button" onClick={()=>setActive('activity')}>See all <ArrowRight size={14}/></button></div><div className="activity-list">{activities.map((a,i)=>{const Icon=a.icon;return <div className="activity-item" key={i}><span className={`activity-icon ${a.tint}`}><Icon size={18}/></span><span className="activity-info"><b>{a.title}</b><small>{a.status}</small></span><span className="activity-amount">{a.amount}</span></div>})}</div></div>
    </section>
    <section className="trust-strip"><span><ShieldCheck size={17}/> Built around your security</span><span><Zap size={17}/> Simple, connected experiences</span><span><MapPinned size={17}/> Made for Kenya</span></section>
  </div>

  const renderExplore = () => <div className="page-content inner-page"><div className="page-title"><p className="eyebrow">DISCOVER SOMETHING NEW</p><h1>Explore PataPlug</h1><p className="muted">All the services you need, connected in one place.</p></div><div className="search-box explore-search"><Search size={18}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search all 16 services..."/>{query&&<button onClick={()=>setQuery('')}><X size={16}/></button>}</div><div className="service-grid explore-grid">{filtered.map(s=><ServiceCard key={s.id} service={s} onClick={openService}/>)}</div>{filtered.length===0&&<div className="empty-state">No matching services. Try a different keyword.</div>}</div>

  const renderActivity = () => <div className="page-content inner-page"><div className="page-title"><p className="eyebrow">YOUR PATAPlUG JOURNEY</p><h1>Activity</h1><p className="muted">Keep track of your orders, bookings and transactions.</p></div><div className="activity-tabs"><button className="active">All activity</button><button>Orders</button><button>Bookings</button><button>Payments</button></div><div className="panel empty-activity"><span className="empty-illustration"><Clock3 size={28}/></span><h3>Your activity will show up here</h3><p>Once you book a ride, order food or use a PataPlug service, you’ll find updates here.</p><button className="primary-btn" onClick={()=>setActive('explore')}>Explore services <ArrowRight size={16}/></button></div></div>

  const renderWallet = () => <div className="page-content inner-page"><div className="page-title"><p className="eyebrow">PAYMENTS, MADE SIMPLE</p><h1>PPay wallet</h1><p className="muted">A connected place for your PataPlug payments.</p></div><div className="wallet-layout"><div className="wallet-card"><div className="wallet-card-head"><span><Wallet size={18}/> PPay</span><span className="wallet-chip">YOUR WALLET</span></div><p className="wallet-label">Available balance</p><h2> KSh 0.00</h2><p className="wallet-note">Your wallet balance will appear here.</p><div className="wallet-actions"><button onClick={()=>setSelected({name:'Add money',desc:'Top up your PPay wallet',detail:'Wallet deposits will be available once payment services are connected.',icon:Plus,tags:['M-Pesa','Deposit']})}><Plus size={16}/> Add money</button><button onClick={()=>setSelected({name:'Send money',desc:'Transfer funds',detail:'Transfers will be available once payment services are connected.',icon:ArrowUpRight,tags:['Transfer','Review']})}><ArrowUpRight size={16}/> Send</button></div></div><div className="panel wallet-side"><span className="safe-icon"><ShieldCheck/></span><h3>Your money, protected</h3><p>Security checks and payment confirmations help keep your transactions safe.</p><div className="wallet-side-row"><span>Payment methods</span><b>Not connected</b></div><div className="wallet-side-row"><span>Recent transactions</span><b>0</b></div></div></div><div className="panel transactions"><div className="section-heading compact"><div><p className="eyebrow">WALLET HISTORY</p><h2>Recent transactions</h2></div></div><div className="empty-state">Your PPay transactions will appear here.</div></div></div>

  const renderContent = () => active==='home'?renderHome():active==='explore'?renderExplore():active==='activity'?renderActivity():active==='wallet'?renderWallet():renderHome()

  return <div className="app-shell">
    <aside className="sidebar"><div className="sidebar-brand"><Brand/></div><div className="workspace-label">WORKSPACE</div><nav className="side-nav">{navItems.map(n=>{const Icon=n.icon;return <button key={n.id} className={active===n.id?'selected':''} onClick={()=>n.id==='nenva'?setNenvaOpen(true):setActive(n.id)}><Icon size={19}/><span>{n.label}</span>{n.id==='nenva'&&<span className="new-badge">AI</span>}</button>})}</nav><div className="sidebar-divider"/><div className="workspace-label">YOUR SERVICES</div><div className="side-service-list">{services.slice(0,6).map(s=>{const Icon=s.icon;return <button key={s.id} onClick={()=>openService(s)}><Icon size={16}/><span>{s.name}</span></button>})}</div><div className="sidebar-bottom"><div className="help-card"><span className="help-icon"><CircleHelp size={18}/></span><b>Need help?</b><p>We’re here whenever you need us.</p><button onClick={()=>setSelected({name:'PataPlug support',desc:'How can we help?',detail:'Support channels will be available here. You can also ask Nenva for help finding your way around PataPlug.',icon:CircleHelp,tags:['Help centre','Contact support']})}>Visit help centre <ArrowUpRight size={13}/></button></div><button className="profile-mini" onClick={()=>setProfileOpen(true)}><span className="avatar">M</span><span><b>My account</b><small>Personal workspace</small></span><Settings size={17}/></button></div></aside>
    <main className="main-area"><header className="topbar"><div className="mobile-brand"><Brand small/></div><div className="breadcrumb"><span>Workspace</span><ChevronRight size={14}/><b>{navItems.find(n=>n.id===active)?.label||'Home'}</b></div><div className="top-actions"><button className="top-icon" onClick={()=>setNoticeOpen(v=>!v)}><Bell size={18}/><i/></button><button className="account-button" onClick={()=>setProfileOpen(true)}><span className="avatar">M</span><span><b>My account</b><small>Personal</small></span><ChevronDown size={15}/></button></div></header>{noticeOpen&&<div className="notice-pop"><b>You’re all caught up</b><span>New updates will appear here.</span></div>}{renderContent()}<footer className="footer"><span>© 2026 PataPlug</span><span>One app. Endless possibilities.</span><button onClick={()=>setSelected({name:'Privacy & safety',desc:'Your trust matters',detail:'Privacy, safety and account controls will be available in this section.',icon:ShieldCheck,tags:['Privacy','Safety']})}>Privacy & safety</button></footer></main>
    <nav className="mobile-nav">{navItems.map(n=>{const Icon=n.icon;return <button key={n.id} className={active===n.id?'active':''} onClick={()=>n.id==='nenva'?setNenvaOpen(true):setActive(n.id)}><Icon size={20}/><span>{n.label}</span></button>})}</nav>
    {nenvaOpen&&<div className="drawer-backdrop" onClick={()=>setNenvaOpen(false)}><section className="nenva-drawer" onClick={e=>e.stopPropagation()}><div className="drawer-head"><div className="nenva-brand"><span className="nenva-orb"><Sparkles size={19}/></span><span><b>Nenva AI</b><small>Your PataPlug assistant</small></span></div><button className="close-btn" onClick={()=>setNenvaOpen(false)}><X/></button></div><div className="ai-intro"><span className="ai-large"><Sparkles size={25}/></span><h2>What can I help you with?</h2><p>Discover services, compare options and plan your next task.</p></div><div className="chat-messages">{messages.map((m,i)=><div className={`chat-message ${m.role}`} key={i}>{m.role==='assistant'&&<span className="chat-avatar"><Sparkles size={14}/></span>}<p>{m.text}</p></div>)}</div><div className="suggestion-row">{['Find a ride','Order food','Find a plumber'].map(s=><button key={s} onClick={()=>sendPrompt(s)}>{s}</button>)}</div><form className="chat-input" onSubmit={e=>{e.preventDefault();sendPrompt()}}><input value={prompt} onChange={e=>setPrompt(e.target.value)} placeholder="Ask Nenva anything..."/><button type="button" className="voice-btn" title="Voice input"><Mic size={18}/></button><button type="submit" className="send-btn"><Send size={17}/></button></form><p className="ai-disclaimer">Nenva can make mistakes. Review details before confirming actions.</p></section></div>}
    {selected&&<div className="modal-backdrop" onClick={()=>setSelected(null)}><section className="service-modal" onClick={e=>e.stopPropagation()}><button className="close-btn modal-close" onClick={()=>setSelected(null)}><X/></button><div className="modal-icon"><selected.icon size={26}/></div><p className="eyebrow">PATAPlUG SERVICE</p><h2>{selected.name}</h2><p className="modal-desc">{selected.detail||selected.desc}</p><div className="modal-tags">{(selected.tags||[]).map(t=><span key={t}>{t}</span>)}</div><div className="modal-info"><ShieldCheck size={18}/><span>Review provider details, pricing and availability before confirming.</span></div><button className="primary-btn full" onClick={()=>{setSelected(null);setActive('explore')}}>Explore this service <ArrowRight size={16}/></button><p className="modal-footnote">Service booking and payment integrations are not connected in this preview.</p></section></div>}
    {profileOpen&&<div className="modal-backdrop" onClick={()=>setProfileOpen(false)}><section className="profile-modal" onClick={e=>e.stopPropagation()}><button className="close-btn modal-close" onClick={()=>setProfileOpen(false)}><X/></button><span className="avatar avatar-large">M</span><h2>Welcome to PataPlug</h2><p className="muted">Your personal account</p><div className="profile-options"><button><UserRound/> Personal details <ChevronRight/></button><button><ShieldCheck/> Security & privacy <ChevronRight/></button><button><Settings/> Preferences <ChevronRight/></button></div><button className="primary-btn full" onClick={()=>setProfileOpen(false)}>Done</button></section></div>}
  </div>
}

export default App

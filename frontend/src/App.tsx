import { useEffect, useMemo, useState } from "react";
import { Search, MapPin, Menu, X, ArrowUpRight, SlidersHorizontal, ChevronDown, Compass, BriefcaseBusiness, Layers3, List, LocateFixed, ShieldCheck, CarFront, Utensils, Package, ShoppingBag, Wrench, BedDouble, CalendarDays, GraduationCap, Stethoscope, House, Dumbbell, PawPrint, Scale, Printer, Recycle, Ticket, Plane, Zap, Truck, Building2, Landmark, ArrowLeft, Phone, Star } from "lucide-react";
import { services, type Service } from "./services";
import AuthPage from "./Auth";

const icons = [CarFront,Utensils,Package,ShoppingBag,ArrowUpRight,Wrench,BedDouble,CalendarDays,ArrowUpRight,Ticket,House,BriefcaseBusiness,GraduationCap,Plane,Stethoscope,ArrowUpRight,ShieldCheck,ArrowUpRight,Landmark,Building2,Truck,House,Zap,ShieldCheck,CarFront,CarFront,GraduationCap,ShieldCheck,Star,Dumbbell,House,ArrowUpRight,ArrowUpRight,PawPrint,Scale,BriefcaseBusiness,Printer,Truck,BriefcaseBusiness,ArrowUpRight,ArrowUpRight,ShoppingBag,House,Star,Landmark,Recycle,Search,Ticket,ArrowUpRight,Dumbbell,Compass];
const categories = ["All services",...Array.from(new Set(services.map(s=>s.category)))];
const actionSets: Record<string,string[]> = {
 PDrive:["Find a taxi","Book a boda","Hire a car","Airport transfer"],
 PFood:["Find restaurants","Browse menus","Order takeaway","Food delivery"],
 PSend:["Send a parcel","Compare couriers","Track a delivery","Request pickup"],
 PMart:["Explore shops","Browse products","Find nearby stores","View offers"],
 PPay:["Payment options","Payment guidance","Supported providers","Payment help"],
 PFix:["Find a technician","Plumbing","Electrical repair","Appliance repair"],
 PStay:["Find accommodation","Hotels","Apartments","Guest houses"],
 PBook:["Find a professional","Available appointments","Popular services","Booking help"],
 PChat:["Customer support","Provider conversations","Help centre","Message information"],
 PEvents:["Events near me","Concerts","Family events","Tickets and venues"],
 PHome:["Home cleaning","Laundry","Gardening","Home assistance"],
 PWork:["Browse jobs","Freelance work","Career opportunities","Employers"],
 PLearn:["Find a tutor","Courses","Training centres","Learning resources"],
 PTravel:["Explore destinations","Tour operators","Plan a trip","Travel services"],
 PHealth:["Find a clinic","Hospitals","Doctors","Health facilities"],
 PFinance:["Budget planner","Track expenses","Savings guidance","Financial tools"],
 PInsure:["Find insurance","Compare cover","Insurance agents","Policy guidance"],
 PTransfer:["Transfer services","Remittance providers","Transfer guidance","Support"],
 PBills:["Electricity","Water","Internet","Bill information"],
 PProperty:["Houses for rent","Property for sale","Land","Commercial property"],
 PMove:["Moving companies","Packing services","Storage","Relocation"],
 PFurnish:["Furniture shops","Interior designers","Home décor","Installation"],
 PEnergy:["Solar providers","Electrical services","Backup power","Energy solutions"],
 PSecure:["Security companies","CCTV installation","Alarm systems","Security support"],
 PAuto:["Mechanics","Car wash","Tyre services","Roadside assistance"],
 PCars:["Cars for sale","Motorcycles","Commercial vehicles","Vehicle parts"],
 PDriveSchool:["Driving schools","Driving instructors","Driving lessons","Course information"],
 PInspect:["Vehicle inspection","Property inspection","Equipment inspection","Inspection providers"],
 PBeauty:["Salons","Barbers","Nail studios","Spas and makeup"],
 PFitness:["Gyms near me","Personal trainers","Sports classes","Fitness centres"],
 PFamily:["Daycare","Childcare","Babysitters","Family support"],
 PCreative:["Photographers","Videographers","Graphic designers","Creative studios"],
 PCare:["Laundry","Dry cleaning","Tailors","Shoe care"],
 PPet:["Veterinary clinics","Pet grooming","Pet boarding","Pet supplies"],
 PLegal:["Find an advocate","Legal consultation","Law firms","Legal information"],
 PConsult:["Accountants","Tax advisers","Auditors","Business consultants"],
 PPrint:["Printing shops","Photocopying","Scanning","Document typing"],
 PLogistics:["Warehousing","Bulk transport","Fulfilment","Distribution"],
 PBusiness:["Virtual assistants","Business administration","Business support","Professional services"],
 PAgro:["Farm inputs","Farm produce","Agricultural services","Farm equipment"],
 PMachinery:["Construction equipment","Farm machinery","Tools for hire","Generators"],
 PWholesale:["Wholesale suppliers","Distributors","Bulk products","Business supplies"],
 PBuild:["Contractors","Building materials","Architects","Engineers"],
 PCommunity:["Volunteer opportunities","Community groups","Charities","Local initiatives"],
 PPublic:["County services","Public offices","Official information","Public resources"],
 PRecycle:["Waste collection","Recycling centres","Scrap buyers","Collection services"],
 PFind:["Report a lost item","Browse found items","Community notices","Safety guidance"],
 PCinema:["Cinemas","Now showing","Movie schedules","Ticket information"],
 PMedia:["Local publications","Podcasts","Creators","Media services"],
 PSports:["Sports grounds","Football pitches","Courts","Coaches"],
 PExplore:["Places to visit","Tours","Experiences","Attractions"]
};
const getServiceFromPath=()=>{const match=window.location.pathname.match(/^\/services\/([a-z0-9-]+)\/?$/i);return match?services.find(s=>s.code.toLowerCase()===match[1].toLowerCase())||null:null;};
function App(){
 const [account,setAccount]=useState<any>(null); const [accountChecked,setAccountChecked]=useState(false);
 useEffect(()=>{
  const token=sessionStorage.getItem("pataplug_user_token");
  if(!token){setAccountChecked(true);return;}
  const base=((import.meta as any).env.VITE_API_BASE_URL||"https://pataplug-api.onrender.com").replace(/\/$/,"");
  fetch(base+"/api/auth/me",{headers:{Authorization:"Bearer "+token}})
   .then(r=>r.ok?r.json():Promise.reject())
   .then(data=>setAccount(data.user||data))
   .catch(()=>{sessionStorage.removeItem("pataplug_user_token");setAccount(null);})
   .finally(()=>setAccountChecked(true));
 },[]);
 const signOut=()=>{sessionStorage.removeItem("pataplug_user_token");setAccount(null);window.location.assign("/");};
 const [query,setQuery]=useState("");
 const [category,setCategory]=useState("All services");
 const [location,setLocation]=useState("Choose your location");
 const [locationOpen,setLocationOpen]=useState(false);
 const [view,setView]=useState<"grid"|"list">("grid");
 const [selected,setSelected]=useState<Service|null>(getServiceFromPath);
 const [mobileMenu,setMobileMenu]=useState(false);
 const [apiBusinesses,setApiBusinesses]=useState<any[]>([]);
 const [loadingBusinesses,setLoadingBusinesses]=useState(false);
 const [activeAction,setActiveAction]=useState("");
 const [serviceSearch,setServiceSearch]=useState("");
 const [origin,setOrigin]=useState("");
 const [destination,setDestination]=useState("");
 const [serviceDate,setServiceDate]=useState("");
 const [pickupCoords,setPickupCoords]=useState<{lat:number;lon:number}|null>(null);
 const [nearbyDrivers,setNearbyDrivers]=useState<any[]>([]);
 const [rideSearchState,setRideSearchState]=useState("idle");
 const [rideClass,setRideClass]=useState("All rides");
 const visibleBusinesses=useMemo(()=>apiBusinesses.filter(b=>!activeAction||[b.display_name,b.description,b.category_code,b.address,b.town].join(" ").toLowerCase().includes(activeAction.toLowerCase().split(" ")[0])),[apiBusinesses,activeAction]);
 const filtered=useMemo(()=>services.filter(s=>(category==="All services"||s.category===category)&&[s.name,s.code,s.description,s.category,...s.keywords].join(" ").toLowerCase().includes(query.toLowerCase())),[query,category]);
 const IconFor=({index}:{index:number})=>{const Icon=icons[index]||Compass;return <Icon size={21} strokeWidth={2.1}/>};
 const navigateHome=()=>{window.history.pushState({},"","/");setSelected(null);setQuery("");};
 const openService=(service:Service)=>{window.history.pushState({},"",`/services/${service.code.toLowerCase()}`);setSelected(service);setQuery("");window.scrollTo({top:0,behavior:"smooth"});};
 useEffect(()=>{const onPop=()=>setSelected(getServiceFromPath());window.addEventListener("popstate",onPop);return()=>window.removeEventListener("popstate",onPop);},[]);
 useEffect(()=>{if(!selected)return;const base=(import.meta as any).env.VITE_API_BASE_URL||"";if(!base){setApiBusinesses([]);return;}let active=true;setLoadingBusinesses(true);fetch(`${base.replace(/\/$/,"")}/api/businesses?category=${encodeURIComponent(selected.code)}&limit=50`).then(r=>{if(!r.ok)throw new Error("Directory unavailable");return r.json();}).then(d=>{if(active)setApiBusinesses(d.items||[]);}).catch(()=>{if(active)setApiBusinesses([]);}).finally(()=>{if(active)setLoadingBusinesses(false);});return()=>{active=false;};},[selected]);
 const chooseLocation=()=>{if(!navigator.geolocation){setLocationOpen(true);return;}navigator.geolocation.getCurrentPosition(p=>{setPickupCoords({lat:p.coords.latitude,lon:p.coords.longitude});setOrigin("Current location");setLocation(`Near you · ${p.coords.latitude.toFixed(3)}, ${p.coords.longitude.toFixed(3)}`);},()=>setLocationOpen(true),{enableHighAccuracy:true,timeout:8000});};
 if (["/login", "/register", "/admin/login", "/admin"].includes(window.location.pathname)) return <AuthPage />;
 return <div className="app-shell">
  <header className="topbar"><a className="brand" href="/" onClick={e=>{e.preventDefault();navigateHome();}}><span className="brand-mark">P</span><span>PataPlug</span></a><nav className="desktop-nav"><a className={!selected?"active":""} href="/" onClick={e=>{e.preventDefault();navigateHome();}}>Discover</a><a href="/#categories" onClick={e=>{if(selected){e.preventDefault();navigateHome();setTimeout(()=>document.getElementById("categories")?.scrollIntoView(),0);}}}>Services</a><a href="/#how" onClick={e=>{if(selected){e.preventDefault();navigateHome();setTimeout(()=>document.getElementById("how")?.scrollIntoView(),0);}}}>How it works</a></nav><div className="header-actions">{account?<><span className="account-link signed-in-label">{account.display_name||account.email||"My account"}</span><button className="account-link" onClick={signOut}>Sign out</button></>:accountChecked?<><a className="account-link" href="/login">Sign in</a><a className="account-link account-primary" href="/register">Create account</a></>:<span className="account-link">Checking account…</span>}<button className="location-button" onClick={()=>setLocationOpen(!locationOpen)}><MapPin size={17}/><span>{location}</span><ChevronDown size={15}/></button><button className="icon-button mobile-toggle" aria-label="Open menu" onClick={()=>setMobileMenu(!mobileMenu)}>{mobileMenu?<X/>:<Menu/>}</button></div></header>
  {mobileMenu&&<div className="mobile-menu"><a href="/" onClick={e=>{e.preventDefault();navigateHome();setMobileMenu(false);}}>Discover</a><a href="/#categories" onClick={e=>{e.preventDefault();navigateHome();setMobileMenu(false);setTimeout(()=>document.getElementById("categories")?.scrollIntoView(),0);}}>Services</a><a href="/#how" onClick={e=>{e.preventDefault();navigateHome();setMobileMenu(false);setTimeout(()=>document.getElementById("how")?.scrollIntoView(),0);}}>How it works</a></div>}
  {locationOpen&&<div className="location-popover"><div className="popover-head"><strong>Set your location</strong><button className="icon-button" onClick={()=>setLocationOpen(false)}><X size={17}/></button></div><p>Choose an area to explore services nearby.</p><button className="gps-option" onClick={()=>{chooseLocation();setLocationOpen(false)}}><LocateFixed size={18}/> Use my current location</button><div className="area-grid">{["Nairobi","Mombasa","Nakuru","Kisumu","Kerugoya","Nyeri","Thika","Eldoret"].map(a=><button key={a} onClick={()=>{setLocation(a+", Kenya");setLocationOpen(false)}}>{a}</button>)}</div><input aria-label="Enter town or neighbourhood" placeholder="Enter town, estate or neighbourhood" onKeyDown={e=>{if(e.key==="Enter"&&e.currentTarget.value.trim()){setLocation(e.currentTarget.value.trim()+", Kenya");setLocationOpen(false)}}}/></div>}
  <main>
   {selected?<section className="module-dashboard">
    <button className="back-link" onClick={navigateHome}><ArrowLeft size={16}/> All services</button>
    <div className="module-heading"><div className="detail-icon"><IconFor index={services.indexOf(selected)}/></div><div><p className="eyebrow">{selected.code} · SERVICE DASHBOARD</p><h1>{selected.name}</h1><p className="detail-copy">{selected.description}</p></div></div>
    <div className="module-url"><span>YOUR SERVICE URL</span><strong>/services/{selected.code.toLowerCase()}</strong><button onClick={()=>navigator.clipboard?.writeText(window.location.href)}>Copy URL</button></div>
    <nav className="service-workspace-nav" aria-label={selected.name+" menu"}>
     <div className="service-workspace-nav-title"><span className="eyebrow">{selected.code} MENU</span><strong>{selected.name}</strong></div>
     <div className="service-workspace-nav-items">{(selected.code==="PDrive"?["Book a ride","Ride options","Trip history","Safety & support"]:actionSets[selected.code]||["Explore services","Find providers","My activity","Help & support"]).map((item,i)=><button key={item} className={(activeAction===item||(selected.code==="PDrive"&&i===0&&!activeAction))?"active":""} onClick={()=>{setActiveAction(item);if(selected.code==="PDrive"&&i===0)document.getElementById("service-workspace")?.scrollIntoView({behavior:"smooth"});else document.getElementById(selected.code==="PDrive"?"ride-results":"provider-directory")?.scrollIntoView({behavior:"smooth",block:"start"});}}>{item}<ArrowUpRight size={14}/></button>)}</div>
    </nav>
    <section className={"service-app "+(selected.code==="PDrive"?"transport-app":selected.code==="PFood"?"food-app":"")} id="service-workspace">
     <div className="service-app-top"><div><span className="eyebrow">{selected.code.toUpperCase()} · YOUR SERVICE</span><h2>{selected.code==="PDrive"?"Where are you going?":selected.code==="PFood"?"Discover food around you":selected.code==="PStay"?"Find your next stay":selected.code==="PSend"?"Where should we deliver?":"Explore "+selected.name.toLowerCase()}</h2><p>{selected.code==="PDrive"?"Choose a ride and enter your trip details.":selected.code==="PFood"?"Find restaurants, menus and meals near your location.":"Search local "+selected.name.toLowerCase()+" options and explore available providers."}</p></div><span className="service-live-tag"><span></span> Kenya</span></div>
     <div className="service-app-layout">
      <div className="service-booking-panel">
       <div className="service-mode-row">{(selected.code==="PDrive"?["All rides","Taxi","Boda boda","Car hire"]:actionSets[selected.code]||["Explore services","Find providers","Browse nearby","Get information"]).map((a,i)=><button key={a} className={(selected.code==="PDrive"?rideClass===a:activeAction===a)||(!activeAction&&i===0)?"selected":""} onClick={()=>selected.code==="PDrive"?setRideClass(a):setActiveAction(a)}>{a}</button>)}</div>
       {selected.code==="PDrive"||selected.code==="PSend"||selected.code==="PMove"||selected.code==="PLogistics"? <div className="trip-fields"><label><span>{selected.code==="PDrive"?"PICKUP LOCATION":"FROM"}</span><div><MapPin size={17}/><input value={origin} onChange={e=>setOrigin(e.target.value)} placeholder="Enter pickup location"/></div></label><label><span>{selected.code==="PDrive"?"DROP-OFF LOCATION":"TO"}</span><div><LocateFixed size={17}/><input value={destination} onChange={e=>setDestination(e.target.value)} placeholder="Where to?"/></div></label></div>:<label className="service-search-field"><span>WHAT ARE YOU LOOKING FOR?</span><div><Search size={17}/><input value={serviceSearch} onChange={e=>setServiceSearch(e.target.value)} placeholder={selected.code==="PFood"?"Restaurants, meals or cuisine":selected.code==="PStay"?"Destination, hotel or apartment":"Search "+selected.name.toLowerCase()}/></div></label>}
       {(selected.code==="PStay"||selected.code==="PBook"||selected.code==="PEvents")&&<label className="service-date-field"><span>{selected.code==="PStay"?"CHECK-IN DATE":selected.code==="PEvents"?"EVENT DATE":"PREFERRED DATE"}</span><input type="date" value={serviceDate} onChange={e=>setServiceDate(e.target.value)}/></label>}
       <button className="service-search-submit" onClick={async()=>{if(selected.code==="PDrive"){if(!destination.trim()||!pickupCoords){setRideSearchState("error");if(!pickupCoords)setLocationOpen(true);return;}setRideSearchState("searching");try{const base=(import.meta as any).env.VITE_API_BASE_URL||"";if(!base)throw new Error("Matching service is not connected.");const p=new URLSearchParams({latitude:String(pickupCoords.lat),longitude:String(pickupCoords.lon),service_code:"PDrive"});const res=await fetch(`${base.replace(/\/$/,"")}/api/providers/nearby?${p}`);if(!res.ok)throw new Error("Search failed");const data=await res.json();setNearbyDrivers(data.items||[]);setRideSearchState((data.items||[]).length?"results":"empty");document.getElementById("ride-results")?.scrollIntoView({behavior:"smooth"});}catch{setRideSearchState("error");}}else{const action=activeAction||(actionSets[selected.code]||["Explore services"])[0];setActiveAction(action);document.getElementById("provider-directory")?.scrollIntoView({behavior:"smooth",block:"start"});}}}><Search size={17}/>{selected.code==="PDrive"?"Find rides near me":selected.code==="PFood"?"Find food near me":selected.code==="PStay"?"Search stays":"Find "+selected.name.toLowerCase()+" options"}<ArrowUpRight size={17}/></button>
       <p className="service-assurance"><ShieldCheck size={14}/>{selected.code==="PDrive"?"Enter your destination and pickup point first. We then match nearby drivers and estimate their arrival.":"Browse options after entering what you need."}</p>
      </div>
      <div className="service-map-panel"><div className="map-grid-art"><div className="map-road road-one"></div><div className="map-road road-two"></div><div className="map-road road-three"></div><div className="map-block block-one"></div><div className="map-block block-two"></div><div className="map-block block-three"></div><div className="map-pin-art"><MapPin size={23}/></div><span className="map-caption"><MapPin size={13}/>{location}</span></div><div className="map-panel-foot"><div><strong>{selected.code==="PDrive"?"Your area, your ride":selected.code==="PFood"?"Local food discovery":"Explore services nearby"}</strong><span>Set your location to see relevant options</span></div><button onClick={chooseLocation}><LocateFixed size={15}/> Use my location</button></div></div>
     </div>
    </section>
    <div className="module-toolbar"><div><span className="eyebrow">EXPLORE {selected.code.toUpperCase()}</span><h2>What would you like to do?</h2><p>Choose an option to explore this service. You can return to all PataPlug services at any time.</p></div><div className="module-location"><MapPin size={16}/>{location}</div></div>
    <div className="module-action-grid">{(actionSets[selected.code]||["Explore services","Find providers","Browse nearby","Get information"]).map((action,i)=><button className={activeAction===action?"module-action active":"module-action"} key={action} onClick={()=>setActiveAction(activeAction===action?"":action)}><span className="module-action-icon"><IconFor index={services.indexOf(selected)}/></span><strong>{action}</strong><span>{i===0?"Explore options in this service":"Browse available information and local options"}</span><ArrowUpRight size={17}/></button>)}</div>
    {selected.code==="PDrive"?<div className="ride-results" id="ride-results"><div className="directory-heading"><div><p className="eyebrow">RIDE MATCHING</p><h2>Drivers who can reach your pickup</h2><p>Matching starts after you enter a destination and set your pickup location.</p></div></div>{rideSearchState==="idle"?<div className="directory-empty"><CarFront size={25}/><strong>Enter your destination to find a ride</strong><span>We will look for suitable drivers around your pickup point.</span></div>:rideSearchState==="searching"?<div className="directory-empty">Searching nearby drivers…</div>:rideSearchState==="error"?<div className="directory-empty"><strong>Complete your trip details</strong><span>Enter a destination and allow location access to search for nearby drivers.</span></div>:rideSearchState==="empty"?<div className="directory-empty"><CarFront size={25}/><strong>No matching drivers found</strong><span>No approved drivers are currently available around this pickup point.</span></div>:<div className="provider-grid">{nearbyDrivers.map(d=><article className="provider-card ride-driver-card" key={d.id}><strong>{d.display_name}</strong><span>{d.vehicle_type||"Driver"}{d.vehicle_registration?" · "+d.vehicle_registration:""}</span><p>{d.distance_km} km away · about {d.eta_minutes} min to pickup</p><p><Star size={13}/> {d.rating??"New"} · {d.completed_jobs||0} completed trips</p><button disabled>Request ride · Coming soon</button></article>)}</div>}</div>:<div className="module-directory" id="provider-directory"><div className="directory-heading"><div><p className="eyebrow">LOCAL DIRECTORY</p><h2>Businesses and providers</h2><p>{activeAction?`Showing matches for ${activeAction}.`:`Published providers offering ${selected.name.toLowerCase()} services.`}</p></div><span className="directory-count">{visibleBusinesses.length} listed</span></div>
     {loadingBusinesses?<div className="directory-empty">Loading local providers…</div>:visibleBusinesses.length?<div className="provider-grid">{visibleBusinesses.map(b=><article className="provider-card" key={b.id}><strong>{b.display_name}</strong><span>{b.town||b.county||"Kenya"}{b.address?" · "+b.address:""}</span><p>{b.description}</p>{b.contact_phone&&<a href={`tel:${b.contact_phone}`}><Phone size={14}/> {b.contact_phone}</a>}</article>)}</div>:<div className="directory-empty"><Building2 size={25}/><strong>No published providers yet</strong><span>When businesses offering {selected.name.toLowerCase()} join and are published, their listings will appear here.</span></div>}
    </div>}
    <div className="module-footer"><ShieldCheck size={17}/> PataPlug helps you discover services. Always confirm provider details and terms before making arrangements.</div>
   </section>:<>
   <section className="hero" id="discover"><div className="hero-copy"><div className="eyebrow"><span className="eyebrow-line"></span> ONE PLATFORM. MANY POSSIBILITIES.</div><h1>Everyday services,<br/><span>within reach.</span></h1><p>Discover trusted services, local businesses and useful places around you. One simple place to find what you need and get things moving.</p><div className="hero-search"><Search size={20}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="What are you looking for today?" aria-label="Search services"/><button onClick={()=>document.getElementById("categories")?.scrollIntoView({behavior:"smooth"})}>Search <ArrowUpRight size={16}/></button></div><div className="hero-meta"><span><MapPin size={15}/> Discover around your location</span><span><ShieldCheck size={15}/> Clear provider information</span></div></div><div className="hero-aside"><div className="aside-card"><div className="aside-top"><span className="aside-label">YOUR LOCAL DISCOVERY</span><Compass size={19}/></div><div className="aside-number">51<span>+</span></div><strong>Service categories</strong><p>From transport and food to home, work and professional services.</p><div className="aside-rule"></div><div className="aside-bottom"><span>Built for everyday life in Kenya</span></div></div><div className="floating-tag"><MapPin size={15}/> Find services around you</div></div></section>
   <section className="quick-section"><div className="section-heading"><div><p className="eyebrow">GET STARTED</p><h2>What do you need today?</h2></div><button className="text-link" onClick={()=>{setCategory("All services");document.getElementById("categories")?.scrollIntoView({behavior:"smooth"})}}>See all services <ArrowUpRight size={16}/></button></div><div className="quick-grid">{services.slice(0,6).map((s,i)=><button className="quick-card" key={s.code} onClick={()=>openService(s)}><span className="quick-icon"><IconFor index={i}/></span><strong>{s.name}</strong><span>{s.description.split(".")[0]}</span><ArrowUpRight className="quick-arrow" size={16}/></button>)}</div></section>
   <section className="catalog-section" id="categories"><div className="section-heading catalog-heading"><div><p className="eyebrow">EXPLORE PATAPLUG</p><h2>All services, one place.</h2><p className="section-subtitle">Browse the categories or search for exactly what you need.</p></div><div className="view-switch"><button className={view==="grid"?"selected":""} onClick={()=>setView("grid")} aria-label="Grid view"><Layers3 size={17}/></button><button className={view==="list"?"selected":""} onClick={()=>setView("list")} aria-label="List view"><List size={17}/></button></div></div><div className="catalog-tools"><div className="filter-scroll">{categories.map(c=><button key={c} className={category===c?"filter-chip active":"filter-chip"} onClick={()=>setCategory(c)}>{c}</button>)}</div><div className="results-line"><span>{filtered.length} categories</span><span><SlidersHorizontal size={15}/> Browse by category</span></div></div><div className={view==="grid"?"service-grid":"service-list"}>{filtered.map(s=>{const i=services.indexOf(s);return <button className="service-card" key={s.code} onClick={()=>openService(s)}><span className="service-icon"><IconFor index={i}/></span><span className="service-info"><span className="service-code">{s.code} <span>· {s.category}</span></span><strong>{s.name}</strong><span className="service-description">{s.description}</span></span><ArrowUpRight className="service-arrow" size={18}/></button>})}</div>{filtered.length===0&&<div className="empty-state"><Search size={25}/><strong>No matching services</strong><span>Try another search or choose a different category.</span><button onClick={()=>{setQuery("");setCategory("All services")}}>Clear filters</button></div>}</section>
   <section className="how-section" id="how"><div><p className="eyebrow">SIMPLE BY DESIGN</p><h2>Find what you need.<br/>Move forward with confidence.</h2><p className="section-subtitle">PataPlug brings everyday services together so you can spend less time searching and more time getting things done.</p></div><div className="steps"><div><span>01</span><div><strong>Discover</strong><p>Search categories and explore services in your area.</p></div></div><div><span>02</span><div><strong>Compare</strong><p>Review provider details, location and available information.</p></div></div><div><span>03</span><div><strong>Connect</strong><p>Use the contact or service options provided when available.</p></div></div></div></section>
   </>}
  </main><footer><a className="brand footer-brand" href="/" onClick={e=>{e.preventDefault();navigateHome();}}><span className="brand-mark">P</span><span>PataPlug</span></a><span>Everyday services, within reach.</span><span>Kenya · Built for everyone</span></footer>
 </div>
}
export default App;

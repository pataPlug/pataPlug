import { useEffect, useMemo, useState } from "react";
import { Search, MapPin, Menu, X, ArrowUpRight, SlidersHorizontal, ChevronDown, Compass, BriefcaseBusiness, Layers3, List, LocateFixed, ShieldCheck, CarFront, Utensils, Package, ShoppingBag, Wrench, BedDouble, CalendarDays, GraduationCap, Stethoscope, House, Dumbbell, PawPrint, Scale, Printer, Recycle, Ticket, Plane, Zap, Truck, Building2, Landmark, ArrowLeft, Phone, Star, UserRound, History } from "lucide-react";
import { services, type Service } from "./services";
import AuthPage from "./Auth";
import ProviderSetup from "./ProviderSetup";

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
 const [serviceRequestMessage,setServiceRequestMessage]=useState("");
 const [genericProviders,setGenericProviders]=useState<any[]>([]);
 const [genericSearchState,setGenericSearchState]=useState("idle");
 const [origin,setOrigin]=useState("");
 const [destination,setDestination]=useState("");
 const [serviceDate,setServiceDate]=useState("");
 const [pickupCoords,setPickupCoords]=useState<{lat:number;lon:number}|null>(null);
 const [pickupAccuracy,setPickupAccuracy]=useState<number|null>(null);
 const [locationError,setLocationError]=useState("");
 const [destinationCoords,setDestinationCoords]=useState<{lat:number;lon:number}|null>(null);
 const [destinationSuggestions,setDestinationSuggestions]=useState<any[]>([]);
 const [destinationLoading,setDestinationLoading]=useState(false);
 const [nearbyDrivers,setNearbyDrivers]=useState<any[]>([]);
 const [rideSearchState,setRideSearchState]=useState("idle");
 const [bookingProviderId,setBookingProviderId]=useState<string|null>(null);
 const [requestView,setRequestView]=useState<"booking"|"history">("booking");
 const [rideHistory,setRideHistory]=useState<any[]>([]);
 const [rideClass,setRideClass]=useState("All rides");
 const visibleBusinesses=useMemo(()=>apiBusinesses.filter(b=>!activeAction||[b.display_name,b.description,b.category_code,b.address,b.town].join(" ").toLowerCase().includes(activeAction.toLowerCase().split(" ")[0])),[apiBusinesses,activeAction]);
 const filtered=useMemo(()=>services.filter(s=>(category==="All services"||s.category===category)&&[s.name,s.code,s.description,s.category,...s.keywords].join(" ").toLowerCase().includes(query.toLowerCase())),[query,category]);
 const IconFor=({index}:{index:number})=>{const Icon=icons[index]||Compass;return <Icon size={21} strokeWidth={2.1}/>};
 const navigateHome=()=>{window.history.pushState({},"","/");setSelected(null);setQuery("");};
 const openService=(service:Service)=>{window.history.pushState({},"",`/services/${service.code.toLowerCase()}`);setSelected(service);setQuery("");window.scrollTo({top:0,behavior:"smooth"});};
 useEffect(()=>{const onPop=()=>setSelected(getServiceFromPath());window.addEventListener("popstate",onPop);return()=>window.removeEventListener("popstate",onPop);},[]);
 useEffect(()=>{if(!selected)return;const base=(import.meta as any).env.VITE_API_BASE_URL||"";if(!base){setApiBusinesses([]);return;}let active=true;setLoadingBusinesses(true);fetch(`${base.replace(/\/$/,"")}/api/businesses?category=${encodeURIComponent(selected.code)}&limit=50`).then(r=>{if(!r.ok)throw new Error("Directory unavailable");return r.json();}).then(d=>{if(active)setApiBusinesses(d.items||[]);}).catch(()=>{if(active)setApiBusinesses([]);}).finally(()=>{if(active)setLoadingBusinesses(false);});return()=>{active=false;};},[selected]);
 const chooseLocation=()=>{
   if(!navigator.geolocation){setLocationError("This browser cannot access GPS. Use a browser with location support or enter your pickup area manually.");setLocationOpen(true);return;}
   setLocationError("");setPickupCoords(null);setPickupAccuracy(null);setOrigin("");setLocation("Requesting location permission…");
   let watchId:number|undefined;let finished=false;let timeoutId:number|undefined;let latestAccuracy:number|null=null;
   const finish=()=>{if(watchId!==undefined){navigator.geolocation.clearWatch(watchId);watchId=undefined;}if(timeoutId!==undefined){window.clearTimeout(timeoutId);timeoutId=undefined;}};
   const fail=(message:string)=>{if(finished)return;finished=true;finish();setPickupCoords(null);setPickupAccuracy(latestAccuracy);setLocation("Location unavailable");setLocationError(message);setLocationOpen(true);};
   const accept=async(p:GeolocationPosition)=>{
    if(finished)return;
    const lat=p.coords.latitude,lon=p.coords.longitude,accuracy=p.coords.accuracy;
    latestAccuracy=accuracy;setPickupAccuracy(accuracy);
    if(!Number.isFinite(accuracy)||accuracy>250){setLocation("Improving GPS accuracy…");return;}
    finished=true;finish();setPickupCoords({lat,lon});setOrigin("Current location");setLocation("Finding your pickup address…");
    try{const params=new URLSearchParams({lat:String(lat),lon:String(lon)});const response=await fetch("https://photon.komoot.io/reverse?"+params.toString());if(!response.ok)throw new Error("Reverse lookup unavailable");const data=await response.json();const place=data.features?.[0]?.properties||{};const label=[place.name,place.street,place.district,place.city||place.town||place.village,place.state].filter((v,i,a)=>v&&a.indexOf(v)===i).join(", ");if(label){setOrigin(label);setLocation(label);}else{setOrigin("Current GPS location");setLocation("Current GPS location");}}catch{setOrigin("Current GPS location");setLocation("Current GPS location");}
   };
   const messages:Record<number,string>={1:"Location is blocked for PataPlug in your browser or device settings. Change this site's Location permission to Allow, then reload PDrive.",2:"Your device could not get a GPS fix. Turn on device Location services and precise location, then try again.",3:"GPS is taking too long. Check device Location services or move somewhere with a clearer view of the sky, then try again."};
   const startWatch=()=>{
    if(finished||watchId!==undefined)return;
    try{
     watchId=navigator.geolocation.watchPosition(accept,error=>{if(error.code===1){fail(messages[1]);}else if(error.code===2){fail(messages[2]);}else{fail(messages[3]);}},{enableHighAccuracy:true,timeout:30000,maximumAge:0});
     timeoutId=window.setTimeout(()=>{if(!finished){fail(latestAccuracy!==null&&latestAccuracy>250?"Your device is only providing an approximate location (±"+Math.round(latestAccuracy)+" m). Enable precise location/GPS and try again.":"GPS did not return a precise location. Check your device Location settings and try again.");}},30000);
    }catch{fail("Could not start GPS. Check your browser and device location settings, then reload PDrive.");}
   };
   const requestPosition=()=>{
    try{
     // getCurrentPosition triggers the browser's native permission prompt when
     // this origin's permission is still set to Ask.
     navigator.geolocation.getCurrentPosition(position=>{
      accept(position);
      if(!finished)startWatch();
     },error=>{
      if(error.code===1){fail(messages[1]);}
      else{startWatch();}
     },{enableHighAccuracy:true,timeout:20000,maximumAge:0});
    }catch{fail("Could not request your location. Check that this page is open over HTTPS and browser location access is available.");}
   };
   // Always call the geolocation API first. This is the browser request that
   // can display its native Allow/Block prompt when permission is still Ask.
   // Do not let Permissions API state suppress the actual request.
   requestPosition();
   // Read permission state only for diagnostics; never use it to skip GPS.
   if(navigator.permissions?.query){
    navigator.permissions.query({name:"geolocation" as PermissionName}).then(permission=>{
     if(permission.state==="denied"&&!finished){
      setLocationError("Chrome or your device currently blocks location for this site. The browser will not show another permission popup until the site permission is reset to Ask or Allow.");
      setLocationOpen(true);
     }
    }).catch(()=>undefined);
   }
  };
  useEffect(()=>{if(selected?.code==="PDrive"&&!pickupCoords)chooseLocation();},[selected?.code]);
  useEffect(()=>{if(selected?.code!=="PDrive"||destinationCoords||destination.trim().length<3){setDestinationSuggestions([]);setDestinationLoading(false);return;}let active=true;const timer=window.setTimeout(async()=>{setDestinationLoading(true);try{const params=new URLSearchParams({q:destination,limit:"6",lang:"en"});if(pickupCoords){params.set("lat",String(pickupCoords.lat));params.set("lon",String(pickupCoords.lon));}const response=await fetch("https://photon.komoot.io/api/?"+params.toString());if(!response.ok)throw new Error("Place search unavailable");const data=await response.json();if(active)setDestinationSuggestions((data.features||[]).map((feature:any)=>{const p=feature.properties||{};const c=feature.geometry?.coordinates||[];return {label:[p.name,p.street,p.district,p.city||p.town||p.village,p.state,p.country].filter((v,i,a)=>v&&a.indexOf(v)===i).join(", "),lat:c[1],lon:c[0],type:p.type};}).filter((place:any)=>place.label&&Number.isFinite(place.lat)&&Number.isFinite(place.lon)));}catch{if(active)setDestinationSuggestions([]);}finally{if(active)setDestinationLoading(false);}},350);return()=>{active=false;window.clearTimeout(timer);};},[destination,destinationCoords,pickupCoords,selected?.code]);
 if (window.location.pathname === "/provider/setup") return <ProviderSetup />;
 if (["/login", "/register", "/admin/login", "/admin"].includes(window.location.pathname)) return <AuthPage />;
 if (selected) {
  const menuItems=selected.code==="PDrive"?["Book a ride","Ride options","Trip history","Safety"]:actionSets[selected.code]||["Discover","Search","My activity","Help"];
  const isDrive=selected.code==="PDrive";
  return <div className="service-fullscreen">
   <header className="service-appbar">
    <button className="service-back" onClick={navigateHome} aria-label="Back to PataPlug"><ArrowLeft size={19}/></button>
    <div className="service-app-brand"><span className="service-app-symbol"><IconFor index={services.indexOf(selected)}/></span><span><strong>{selected.name}</strong><small>{selected.code} · PataPlug</small></span></div>
    <div className="service-appbar-right"><span className="service-location-pill"><MapPin size={14}/>{location}</span><button className="service-profile" aria-label="Provider workspace" title="Offer services" onClick={()=>window.location.assign("/provider/setup")}><UserRound size={18}/></button></div>
   </header>
   <div className="service-app-body">
    <aside className="service-side-menu"><span className="service-menu-label">{selected.code} WORKSPACE</span>{menuItems.map((item,i)=><button key={item} className={(activeAction===item||(!activeAction&&i===0))?"active":""} onClick={async()=>{setActiveAction(item);if(isDrive&&i===2){const token=sessionStorage.getItem("pataplug_user_token");if(!token){window.location.assign("/login");return;}try{const base=((import.meta as any).env.VITE_API_BASE_URL||"https://pataplug-api.onrender.com").replace(/\/$/,"");const response=await fetch(base+"/api/requests",{headers:{Authorization:"Bearer "+token}});const data=await response.json();if(!response.ok)throw new Error(data.detail||"Could not load trip history.");setRideHistory((data.items||[]).filter((r:any)=>r.service_code==="PDrive"));setRequestView("history");}catch{setRideHistory([]);setRequestView("history");}}else if(isDrive&&i===0){setRequestView("booking");document.getElementById("full-booking")?.scrollIntoView({behavior:"smooth"});}else document.getElementById("full-service-content")?.scrollIntoView({behavior:"smooth"});}}><span>{i===0?<Compass size={17}/>:i===1?<CarFront size={17}/>:i===2?<History size={17}/>:<ShieldCheck size={17}/>}</span>{item}</button>)}<div className="service-side-bottom"><ShieldCheck size={15}/> Secure PataPlug services</div></aside>
    <main className={"service-main "+(isDrive?"drive-main":"")}>
     <div className="service-main-heading"><div><span className="service-menu-label">{selected.code} · {isDrive?"RIDE BOOKING":"SERVICE WORKSPACE"}</span><h1>{isDrive?"Where to?":selected.name}</h1><p>{isDrive?"Choose your destination and we'll find rides near your pickup.":selected.description}</p></div><span className="service-country">Kenya</span></div>
     {isDrive?<div className="drive-screen" id="full-booking">
      <div className="drive-map"><iframe className="drive-live-map" title="Live OpenStreetMap map" src={(()=>{const lat=pickupCoords?.lat??-0.3;const lon=pickupCoords?.lon??37.9;const d=0.035;return `https://www.openstreetmap.org/export/embed.html?bbox=${lon-d}%2C${lat-d}%2C${lon+d}%2C${lat+d}&layer=mapnik&marker=${lat}%2C${lon}`;})()} loading="lazy" referrerPolicy="no-referrer-when-downgrade"/><div className="drive-map-label">{location}</div><button className="drive-map-locate" onClick={chooseLocation}><LocateFixed size={18}/></button><div className="drive-map-attribution">© OpenStreetMap contributors</div></div>
      <section className="drive-booking-card"><div className="drive-booking-title"><div><span className="service-menu-label">PLAN YOUR JOURNEY</span><h2>Get a ride</h2></div><span className="drive-safety"><ShieldCheck size={15}/> Safer trips</span></div>
       {!pickupCoords&&<div className="drive-location-permission" role="status"><div className="drive-location-permission-icon"><LocateFixed size={22}/></div><div className="drive-location-permission-copy"><strong>{locationError?"Location access needed":"Allow PataPlug to use your location"}</strong><p>{locationError||"Enable precise location so PDrive can set your pickup point automatically and find nearby drivers."}</p><button type="button" className="drive-location-enable" onClick={chooseLocation}><LocateFixed size={16}/>{locationError?"Try location access again":"Enable location"}</button><small>If Chrome previously blocked access: tap the site icon beside the address, open Site settings, set Location to Allow, then reload PDrive.</small></div></div>}
       {pickupCoords&&locationError&&<p className="drive-inline-message">{locationError}</p>}
       <div className="drive-ride-types">{["All rides","Taxi","Boda boda","Car hire"].map(x=><button key={x} className={rideClass===x?"active":""} onClick={()=>setRideClass(x)}>{x}</button>)}</div>
       <div className="drive-inputs"><label><span className="drive-dot pickup-dot"></span><div><small>PICKUP {pickupAccuracy!==null&&<small> · GPS ±{Math.round(pickupAccuracy)} m</small>}</small><input value={origin} onChange={e=>{setOrigin(e.target.value);setPickupCoords(null);setPickupAccuracy(null);setLocationError("");}} placeholder="Choose pickup location"/></div><button onClick={chooseLocation} aria-label="Refresh precise GPS location"><LocateFixed size={17}/></button></label><div className="drive-input-connector"></div><label><span className="drive-dot destination-dot"></span><div><small>DESTINATION</small><input value={destination} onChange={e=>{setDestination(e.target.value);setDestinationCoords(null);}} placeholder="Search a place, street or landmark" autoComplete="off"/></div></label></div>{(destinationSuggestions.length>0||destinationLoading||destination.trim().length>=3)&&<div className="destination-suggestions" role="listbox" aria-label="Destination suggestions">{destinationLoading&&<p>Finding places…</p>}{!destinationLoading&&destinationSuggestions.map((place:any,i:number)=><button type="button" role="option" key={place.label+"-"+i} onClick={()=>{setDestination(place.label);setDestinationCoords({lat:place.lat,lon:place.lon});setDestinationSuggestions([]);}}><MapPin size={15}/><span>{place.label}</span></button>)}{!destinationLoading&&destinationSuggestions.length===0&&<p>No matching places found. Try a nearby landmark or estate name.</p>}</div>}
       <button className="drive-find-button" onClick={async()=>{if(!destination.trim()||!destinationCoords||!pickupCoords){setRideSearchState("error");if(!pickupCoords)chooseLocation();return;}setRideSearchState("searching");try{const base=(import.meta as any).env.VITE_API_BASE_URL||"";if(!base)throw new Error("Matching service unavailable");const p=new URLSearchParams({latitude:String(pickupCoords.lat),longitude:String(pickupCoords.lon),service_code:"PDrive"});const res=await fetch(base.replace(/\/$/,"")+"/api/providers/nearby?"+p);if(!res.ok)throw new Error("Search failed");const data=await res.json();setNearbyDrivers(data.items||[]);setRideSearchState((data.items||[]).length?"results":"empty");}catch{setRideSearchState("error");}}}>{rideSearchState==="searching"?"Finding nearby rides…":"See available rides"}<ArrowUpRight size={18}/></button>
       {rideSearchState==="error"&&<p className="drive-inline-message">Choose a destination from the place suggestions and allow location access to find nearby drivers.</p>}
       <div className="drive-results" id="full-service-content">{rideSearchState==="idle"?<div className="drive-results-hint"><CarFront size={19}/><span>Ride options will appear here after you enter your trip.</span></div>:rideSearchState==="searching"?<div className="drive-results-hint">Searching for nearby drivers…</div>:rideSearchState==="empty"?<div className="drive-results-hint">No matching drivers are available around this pickup yet.</div>:rideSearchState==="results"?nearbyDrivers.map(d=><article className="drive-driver" key={d.id}><span className="drive-car-icon"><CarFront size={23}/></span><div><strong>{d.service_title||d.vehicle_type||"Driver"}</strong><small>{d.display_name} · {d.distance_km} km away · about {d.eta_minutes} min to pickup</small></div><div className="drive-driver-rating"><Star size={13}/>{d.rating??"New"}</div><button onClick={async()=>{const token=sessionStorage.getItem("pataplug_user_token");if(!token){window.location.assign("/login");return;}setBookingProviderId(d.id);try{const base=((import.meta as any).env.VITE_API_BASE_URL||"https://pataplug-api.onrender.com").replace(/\/$/,"");const response=await fetch(base+"/api/requests",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify({service_code:"PDrive",request_data:{ride_class:rideClass,provider_name:d.display_name,offering_id:d.offering_id},pickup_label:origin||location,pickup_latitude:pickupCoords?.lat,pickup_longitude:pickupCoords?.lon,destination_label:destination,destination_latitude:destinationCoords?.lat,destination_longitude:destinationCoords?.lon,selected_provider_user_id:d.id,idempotency_key:(globalThis.crypto?.randomUUID?.()||("PP"+Date.now()+Math.random().toString(36).slice(2,10)))})});const result=await response.json();if(!response.ok)throw new Error(result.detail||"Could not send ride request");setRideSearchState("requested");}catch(error){setBookingProviderId(null);setRideSearchState("error");}}} disabled={bookingProviderId===d.id}>{bookingProviderId===d.id?"Sending…":"Request ride"}</button></article>):rideSearchState==="requested"?<div className="drive-results-hint"><ShieldCheck size={19}/><span>Your ride request has been sent. The provider must accept it before the trip is confirmed.</span></div>:null}</div>
      </section>
      {requestView==="history"&&<section className="drive-history"><div className="drive-history-heading"><div><span className="service-menu-label">YOUR PDRIVE ACTIVITY</span><h2>Trip history and live requests</h2></div><button onClick={async()=>{const token=sessionStorage.getItem("pataplug_user_token");if(!token)return;const base=((import.meta as any).env.VITE_API_BASE_URL||"https://pataplug-api.onrender.com").replace(/\/$/,"");const response=await fetch(base+"/api/requests",{headers:{Authorization:"Bearer "+token}});const data=await response.json();if(response.ok)setRideHistory((data.items||[]).filter((r:any)=>r.service_code==="PDrive"));}}>Refresh</button></div>{rideHistory.length?rideHistory.map((trip:any)=><article key={trip.id}><div><strong>{trip.reference} · {trip.status.replace("_"," ")}</strong><small>{trip.pickup_label||"Pickup"}{trip.destination_label?" → "+trip.destination_label:""}</small><small>{trip.provider_name||"Waiting for a provider"} · {new Date(trip.created_at).toLocaleString()}</small></div>{["searching","offered","accepted"].includes(trip.status)&&<button onClick={async()=>{const token=sessionStorage.getItem("pataplug_user_token");if(!token)return;const base=((import.meta as any).env.VITE_API_BASE_URL||"https://pataplug-api.onrender.com").replace(/\/$/,"");const response=await fetch(base+"/api/requests/"+trip.id+"/status",{method:"PATCH",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify({status:"cancelled",note:"Cancelled by customer."})});if(response.ok)setRideHistory(items=>items.map(item=>item.id===trip.id?{...item,status:"cancelled"}:item));}}>Cancel</button>}</article>):<p>No PDrive trips have been requested from this account yet.</p>}</section>}
     </div>:<div className="service-generic-screen" id="full-service-content"><section className="service-generic-search"><span className="service-menu-label">START HERE</span><h2>What do you need?</h2><div className="service-generic-field"><Search size={18}/><input value={serviceSearch} onChange={e=>setServiceSearch(e.target.value)} placeholder={"Search "+selected.name.toLowerCase()}/></div><div className="service-generic-actions">{menuItems.map((item,i)=><button key={item} className={activeAction===item?"active":""} onClick={()=>setActiveAction(item)}>{item}<ArrowUpRight size={16}/></button>)}</div><button className="drive-find-button" onClick={async()=>{const action=activeAction||menuItems[0];setActiveAction(action);if(!pickupCoords){setServiceRequestMessage("Allow location access so we can find providers near you.");chooseLocation();return;}setGenericSearchState("searching");setServiceRequestMessage("");try{const base=((import.meta as any).env.VITE_API_BASE_URL||"https://pataplug-api.onrender.com").replace(/\/$/,"");const params=new URLSearchParams({latitude:String(pickupCoords.lat),longitude:String(pickupCoords.lon),service_code:selected.code});const response=await fetch(base+"/api/providers/nearby?"+params);const data=await response.json();if(!response.ok)throw new Error(data.detail||"Provider search failed.");setGenericProviders(data.items||[]);setGenericSearchState((data.items||[]).length?"results":"empty");}catch(error){setGenericSearchState("error");setServiceRequestMessage(error instanceof Error?error.message:"Provider search failed.");}}}>{genericSearchState==="searching"?"Finding nearby providers…":"Find available providers"} <ArrowUpRight size={18}/></button>{serviceRequestMessage&&<p className="service-request-message">{serviceRequestMessage}</p>}{genericSearchState!=="idle"&&<section className="generic-provider-results"><div className="drive-history-heading"><div><span className="service-menu-label">{selected.code} · NEARBY MATCHES</span><h2>People who can help</h2></div></div>{genericSearchState==="searching"?<p>Searching nearby providers…</p>:genericSearchState==="empty"?<p>No verified, available providers are near this location yet.</p>:genericSearchState==="error"?<p>Provider search is unavailable. Please try again.</p>:genericProviders.map(provider=><article key={provider.id}><div><strong>{provider.display_name}</strong><small>{provider.service_title} · {provider.distance_km} km away · about {provider.eta_minutes} min</small><small>{provider.rating??"New"} rating · {provider.completed_jobs||0} completed services</small></div><button onClick={async()=>{const token=sessionStorage.getItem("pataplug_user_token");if(!token){window.location.assign("/login");return;}try{const base=((import.meta as any).env.VITE_API_BASE_URL||"https://pataplug-api.onrender.com").replace(/\/$/,"");const response=await fetch(base+"/api/requests",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify({service_code:selected.code,request_data:{action:activeAction||menuItems[0],query:serviceSearch,offering_id:provider.offering_id},pickup_label:location,pickup_latitude:pickupCoords?.lat,pickup_longitude:pickupCoords?.lon,selected_provider_user_id:provider.id,idempotency_key:(globalThis.crypto?.randomUUID?.()||("PP"+Date.now()+Math.random().toString(36).slice(2,10)))})});const result=await response.json();if(!response.ok)throw new Error(result.detail||"Could not send request.");setServiceRequestMessage("Request "+result.request.reference+" sent to "+provider.display_name+". Waiting for acceptance.");}catch(error){setServiceRequestMessage(error instanceof Error?error.message:"Request failed.");}}}>Request service</button></article>)}</section>}</section><section className="service-generic-map"><iframe className="drive-live-map" title="Live service area map" src={(()=>{const lat=pickupCoords?.lat??-0.3;const lon=pickupCoords?.lon??37.9;const d=0.035;return `https://www.openstreetmap.org/export/embed.html?bbox=${lon-d}%2C${lat-d}%2C${lon+d}%2C${lat+d}&layer=mapnik&marker=${lat}%2C${lon}`;})()} loading="lazy" referrerPolicy="no-referrer-when-downgrade"/><div className="drive-map-label">{location}</div><button className="drive-map-locate" onClick={chooseLocation}><LocateFixed size={18}/></button><p>© OpenStreetMap contributors</p></section></div>}
    </main>
   </div>
  </div>;
 }
 return <div className="app-shell">
  <header className="topbar"><a className="brand" href="/" onClick={e=>{e.preventDefault();navigateHome();}}><span className="brand-mark">P</span><span>PataPlug</span></a><nav className="desktop-nav"><a className={!selected?"active":""} href="/" onClick={e=>{e.preventDefault();navigateHome();}}>Discover</a><a href="/#categories" onClick={e=>{if(selected){e.preventDefault();navigateHome();setTimeout(()=>document.getElementById("categories")?.scrollIntoView(),0);}}}>Services</a><a href="/#how" onClick={e=>{if(selected){e.preventDefault();navigateHome();setTimeout(()=>document.getElementById("how")?.scrollIntoView(),0);}}}>How it works</a></nav><div className="header-actions">{account?<><span className="account-link signed-in-label">{account.display_name||account.email||"My account"}</span><button className="account-link" onClick={signOut}>Sign out</button></>:accountChecked?<><a className="account-link" href="/login">Sign in</a><a className="account-link account-primary" href="/register">Create account</a></>:<span className="account-link">Checking account…</span>}<button className="location-button" onClick={()=>setLocationOpen(!locationOpen)}><MapPin size={17}/><span>{location}</span><ChevronDown size={15}/></button><button className="icon-button mobile-toggle" aria-label="Open menu" onClick={()=>setMobileMenu(!mobileMenu)}>{mobileMenu?<X/>:<Menu/>}</button></div></header>
  {mobileMenu&&<div className="mobile-menu"><a href="/" onClick={e=>{e.preventDefault();navigateHome();setMobileMenu(false);}}>Discover</a><a href="/#categories" onClick={e=>{e.preventDefault();navigateHome();setMobileMenu(false);setTimeout(()=>document.getElementById("categories")?.scrollIntoView(),0);}}>Services</a><a href="/#how" onClick={e=>{e.preventDefault();navigateHome();setMobileMenu(false);setTimeout(()=>document.getElementById("how")?.scrollIntoView(),0);}}>How it works</a></div>}
  {locationOpen&&<div className="location-popover"><div className="popover-head"><strong>Set your location</strong><button className="icon-button" onClick={()=>setLocationOpen(false)}><X size={17}/></button></div><p>Choose an area to explore services nearby.</p><button className="gps-option" onClick={()=>{chooseLocation();setLocationOpen(false)}}><LocateFixed size={18}/> Use my current location</button><div className="area-grid">{["Nairobi","Mombasa","Nakuru","Kisumu","Kerugoya","Nyeri","Thika","Eldoret"].map(a=><button key={a} onClick={()=>{setLocation(a+", Kenya");setLocationOpen(false)}}>{a}</button>)}</div><input aria-label="Enter town or neighbourhood" placeholder="Enter town, estate or neighbourhood" onKeyDown={e=>{if(e.key==="Enter"&&e.currentTarget.value.trim()){setLocation(e.currentTarget.value.trim()+", Kenya");setLocationOpen(false)}}}/></div>}
  <main>
   <>
   <section className="hero" id="discover"><div className="hero-copy"><div className="eyebrow"><span className="eyebrow-line"></span> ONE PLATFORM. MANY POSSIBILITIES.</div><h1>Everyday services,<br/><span>within reach.</span></h1><p>Discover trusted services, local businesses and useful places around you. One simple place to find what you need and get things moving.</p><div className="hero-search"><Search size={20}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="What are you looking for today?" aria-label="Search services"/><button onClick={()=>document.getElementById("categories")?.scrollIntoView({behavior:"smooth"})}>Search <ArrowUpRight size={16}/></button></div><div className="hero-meta"><span><MapPin size={15}/> Discover around your location</span><span><ShieldCheck size={15}/> Clear provider information</span></div></div><div className="hero-aside"><div className="aside-card"><div className="aside-top"><span className="aside-label">YOUR LOCAL DISCOVERY</span><Compass size={19}/></div><div className="aside-number">51<span>+</span></div><strong>Service categories</strong><p>From transport and food to home, work and professional services.</p><div className="aside-rule"></div><div className="aside-bottom"><span>Built for everyday life in Kenya</span></div></div><div className="floating-tag"><MapPin size={15}/> Find services around you</div></div></section>
   <section className="quick-section"><div className="section-heading"><div><p className="eyebrow">GET STARTED</p><h2>What do you need today?</h2></div><button className="text-link" onClick={()=>{setCategory("All services");document.getElementById("categories")?.scrollIntoView({behavior:"smooth"})}}>See all services <ArrowUpRight size={16}/></button></div><div className="quick-grid">{services.slice(0,6).map((s,i)=><button className="quick-card" key={s.code} onClick={()=>openService(s)}><span className="quick-icon"><IconFor index={i}/></span><strong>{s.name}</strong><span>{s.description.split(".")[0]}</span><ArrowUpRight className="quick-arrow" size={16}/></button>)}</div></section>
   <section className="catalog-section" id="categories"><div className="section-heading catalog-heading"><div><p className="eyebrow">EXPLORE PATAPLUG</p><h2>All services, one place.</h2><p className="section-subtitle">Browse the categories or search for exactly what you need.</p></div><div className="view-switch"><button className={view==="grid"?"selected":""} onClick={()=>setView("grid")} aria-label="Grid view"><Layers3 size={17}/></button><button className={view==="list"?"selected":""} onClick={()=>setView("list")} aria-label="List view"><List size={17}/></button></div></div><div className="catalog-tools"><div className="filter-scroll">{categories.map(c=><button key={c} className={category===c?"filter-chip active":"filter-chip"} onClick={()=>setCategory(c)}>{c}</button>)}</div><div className="results-line"><span>{filtered.length} categories</span><span><SlidersHorizontal size={15}/> Browse by category</span></div></div><div className={view==="grid"?"service-grid":"service-list"}>{filtered.map(s=>{const i=services.indexOf(s);return <button className="service-card" key={s.code} onClick={()=>openService(s)}><span className="service-icon"><IconFor index={i}/></span><span className="service-info"><span className="service-code">{s.code} <span>· {s.category}</span></span><strong>{s.name}</strong><span className="service-description">{s.description}</span></span><ArrowUpRight className="service-arrow" size={18}/></button>})}</div>{filtered.length===0&&<div className="empty-state"><Search size={25}/><strong>No matching services</strong><span>Try another search or choose a different category.</span><button onClick={()=>{setQuery("");setCategory("All services")}}>Clear filters</button></div>}</section>
   <section className="how-section" id="how"><div><p className="eyebrow">SIMPLE BY DESIGN</p><h2>Find what you need.<br/>Move forward with confidence.</h2><p className="section-subtitle">PataPlug brings everyday services together so you can spend less time searching and more time getting things done.</p></div><div className="steps"><div><span>01</span><div><strong>Discover</strong><p>Search categories and explore services in your area.</p></div></div><div><span>02</span><div><strong>Compare</strong><p>Review provider details, location and available information.</p></div></div><div><span>03</span><div><strong>Connect</strong><p>Use the contact or service options provided when available.</p></div></div></div></section>
   </>
  </main><footer><a className="brand footer-brand" href="/" onClick={e=>{e.preventDefault();navigateHome();}}><span className="brand-mark">P</span><span>PataPlug</span></a><span>Everyday services, within reach.</span><span>Kenya · Built for everyone</span></footer>
 </div>
}
export default App;

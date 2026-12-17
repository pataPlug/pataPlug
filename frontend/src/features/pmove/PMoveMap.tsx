import {useEffect,useMemo,useState} from "react";
import {MapContainer,TileLayer,Marker,Polyline, useMap} from "react-leaflet";
import L,{type LatLngExpression} from "leaflet";
import "leaflet/dist/leaflet.css";
import "./PMoveMap.css";

type Point={lat:number;lon:number;label:string};
type Suggestion={display_name:string;lat:string;lon:string};
const greenIcon=new L.DivIcon({className:"pmove-map-marker",html:'<span class="pmove-marker-dot"></span>',iconSize:[24,24],iconAnchor:[12,12]});
const amberIcon=new L.DivIcon({className:"pmove-map-marker",html:'<span class="pmove-marker-dot destination"></span>',iconSize:[24,24],iconAnchor:[12,12]});

function FitRoute({points}:{points:LatLngExpression[]}){
 const map=useMap();
 useEffect(()=>{if(points.length===1)map.setView(points[0],15);else if(points.length>1)map.fitBounds(L.latLngBounds(points),{padding:[35,35]});},[map,points]);
 return null;
}
async function searchPlace(query:string):Promise<Point|null>{
 if(query.trim().length<3)return null;
 const url="https://nominatim.openstreetmap.org/search?format=jsonv2&limit=1&countrycodes=ke&q="+encodeURIComponent(query+", Kenya");
 const res=await fetch(url,{headers:{Accept:"application/json"}});
 if(!res.ok)throw new Error("Map search is temporarily unavailable.");
 const data=await res.json() as Suggestion[];
 if(!data.length)return null;
 return {lat:Number(data[0].lat),lon:Number(data[0].lon),label:data[0].display_name};
}
export function PMoveMap({pickup,destination,onPickupChange,onDestinationChange}:{pickup:string;destination:string;onPickupChange:(v:string)=>void;onDestinationChange:(v:string)=>void}){
 const [current,setCurrent]=useState<Point|null>(null);
 const [pickupPoint,setPickupPoint]=useState<Point|null>(null);
 const [destinationPoint,setDestinationPoint]=useState<Point|null>(null);
 const [route,setRoute]=useState<[number,number][]>([]);
 const [distance,setDistance]=useState("");
 const [mapError,setMapError]=useState("");
 const [searching,setSearching]=useState(false);
 const center:LatLngExpression=current?[current.lat,current.lon]:[-0.3031,36.0800];
 const points=useMemo<LatLngExpression[]>(()=>[...(pickupPoint?[[pickupPoint.lat,pickupPoint.lon] as LatLngExpression]:[]),...(destinationPoint?[[destinationPoint.lat,destinationPoint.lon] as LatLngExpression]:[]),...(!pickupPoint&&current?[[current.lat,current.lon] as LatLngExpression]:[])],[pickupPoint,destinationPoint,current]);

 useEffect(()=>{
  if(!navigator.geolocation){setMapError("Your browser does not support location.");return;}
  const id=navigator.geolocation.watchPosition(pos=>setCurrent({lat:pos.coords.latitude,lon:pos.coords.longitude,label:"Your current location"}),()=>setMapError("Allow location access to show your current position."),{enableHighAccuracy:true,maximumAge:10000,timeout:15000});
  return ()=>navigator.geolocation.clearWatch(id);
 },[]);

 useEffect(()=>{
  let cancelled=false;
  const timer=window.setTimeout(async()=>{
   if(pickup.trim().length<3||pickup.trim()==="My current location"){return;}
   try{const p=await searchPlace(pickup);if(!cancelled)setPickupPoint(p);}
   catch(e){if(!cancelled)setMapError(e instanceof Error?e.message:"Could not find pickup.");}
  },650);
  return ()=>{cancelled=true;window.clearTimeout(timer);};
 },[pickup]);

 useEffect(()=>{
  let cancelled=false;
  const timer=window.setTimeout(async()=>{
   if(destination.trim().length<3){setDestinationPoint(null);return;}
   try{const p=await searchPlace(destination);if(!cancelled)setDestinationPoint(p);}
   catch(e){if(!cancelled)setMapError(e instanceof Error?e.message:"Could not find destination.");}
  },650);
  return ()=>{cancelled=true;window.clearTimeout(timer);};
 },[destination]);

 useEffect(()=>{
  let cancelled=false;
  async function getRoute(){
   if(!pickupPoint||!destinationPoint){setRoute([]);setDistance("");return;}
   try{
    const url=`https://router.project-osrm.org/route/v1/driving/${pickupPoint.lon},${pickupPoint.lat};${destinationPoint.lon},${destinationPoint.lat}?overview=full&geometries=geojson`;
    const res=await fetch(url);if(!res.ok)throw new Error("Route service unavailable.");
    const data=await res.json();
    const found=data.routes?.[0];
    if(!found)throw new Error("No driving route found for these locations.");
    if(!cancelled){setRoute(found.geometry.coordinates.map((c:number[])=>[c[1],c[0]]));setDistance(`${(found.distance/1000).toFixed(1)} km`);}
   }catch(e){if(!cancelled){setRoute([]);setMapError(e instanceof Error?e.message:"Unable to calculate route.");}}
  }
  getRoute();return ()=>{cancelled=true;};
 },[pickupPoint,destinationPoint]);

 async function useMyLocation(){
  if(!current){setMapError("Waiting for your device location. Please allow location access.");return;}
  setPickupPoint(current);onPickupChange("My current location");
 }
 async function findLocations(){
  setSearching(true);setMapError("");
  try{
   const [p,d]=await Promise.all([searchPlace(pickup),searchPlace(destination)]);
   if(!p)throw new Error("Pickup location not found. Try a more specific place name.");
   if(!d)throw new Error("Destination not found. Try a more specific place name.");
   setPickupPoint(p);setDestinationPoint(d);
  }catch(e){setMapError(e instanceof Error?e.message:"Could not find these locations.");}
  finally{setSearching(false);}
 }

 return <section className="pmove-map-panel">
  <div className="pmove-map-heading"><div><strong>Map & location</strong><span>Road map · Device GPS when permitted</span></div><button type="button" onClick={useMyLocation}>◎ Use my location</button></div>
  <MapContainer center={center} zoom={13} scrollWheelZoom className="pmove-map-canvas">
   <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/>
   {current&&<Marker position={[current.lat,current.lon]} icon={greenIcon}/>}
   {pickupPoint&&<Marker position={[pickupPoint.lat,pickupPoint.lon]} icon={greenIcon}/>}
   {destinationPoint&&<Marker position={[destinationPoint.lat,destinationPoint.lon]} icon={amberIcon}/>}
   {route.length>0&&<Polyline positions={route} pathOptions={{color:"#116b4c",weight:5,opacity:.85}}/>}
   <FitRoute points={points}/>
  </MapContainer>
  <div className="pmove-map-controls"><button type="button" onClick={useMyLocation}>Locate me</button><button type="button" onClick={findLocations} disabled={searching}>{searching?"Finding route…":"Show route"}</button>{distance&&<strong>{distance}</strong>}</div>
  {mapError&&<p className="pmove-map-error">{mapError}</p>}
  <p className="pmove-map-attribution">Map data © OpenStreetMap contributors · Route via OSRM. Live driver tracking and traffic conditions are not connected.</p>
 </section>;
}

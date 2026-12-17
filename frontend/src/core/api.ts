const configured=(import.meta.env.VITE_API_URL||"").trim();
const base=configured?(configured.startsWith("http")?configured:`https://${configured}`).replace(/\/$/,""):"";

async function request<T>(path:string,init:RequestInit={}):Promise<T>{
  if(!base)throw new Error("PMove service is not connected. The API URL is not configured.");
  const response=await fetch(`${base}${path}`,{
    ...init,
    headers:{Accept:"application/json","Content-Type":"application/json",...(init.headers||{})}
  });
  const payload=await response.json().catch(()=>({}));
  if(!response.ok)throw new Error(payload.message||`API request failed: ${response.status}`);
  return payload as T;
}
export async function apiGet<T>(path:string):Promise<T>{return request<T>(path);}
export async function apiPost<T>(path:string,body:unknown):Promise<T>{
  return request<T>(path,{method:"POST",body:JSON.stringify(body)});
}

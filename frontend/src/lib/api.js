const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

export async function getDemoOverview() {
  if (!API_BASE) return null;
  const response = await fetch(`${API_BASE}/api/v1/demo/overview`, { headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(`PataPlug API returned ${response.status}`);
  return response.json();
}

export async function getApiHealth() {
  if (!API_BASE) return { status: "not-configured" };
  const response = await fetch(`${API_BASE}/health`);
  if (!response.ok) throw new Error("API health check failed");
  return response.json();
}

let key = crypto.randomUUID();
try {
  const saved = sessionStorage.getItem("insightiq.workspace");
  if (saved) key = saved as typeof key;
  else sessionStorage.setItem("insightiq.workspace", key);
} catch { /* Storage disabled. Use an in-memory session until reload. */ }

export async function request(path = "", options: RequestInit = {}) {
  const response = await fetch("/api/datasets" + path, {
    ...options,
    headers: { Authorization: "Bearer " + key },
    signal: options.signal ?? AbortSignal.timeout(60000),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(typeof error?.detail === "string" ? error.detail : "Request failed. Check the API connection.");
  }
  return response.status === 204 ? null : response.json();
}

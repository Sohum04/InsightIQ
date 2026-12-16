export async function checkHealth(request = fetch) {
  try {
    const response = await request("/api/health", {
      signal: AbortSignal.timeout(5000),
      cache: "no-store",
    });
    if (!response.ok) return false;
    const body = await response.json();
    return body.service === "insightiq" && body.status === "ok";
  } catch {
    return false;
  }
}

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const DEFAULT_ACCOUNT_ID = process.env.NEXT_PUBLIC_ACCOUNT_ID;

async function handleJson(res: Response) {
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed ${res.status}`);
  }
  return res.json();
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE_URL}/health`);
  return handleJson(res);
}

export async function fetchVideos(accountId?: string) {
  const id = accountId || DEFAULT_ACCOUNT_ID;
  if (!id) throw new Error("Missing account id");
  const res = await fetch(`${API_BASE_URL}/videos?account_id=${id}`);
  return handleJson(res);
}

export async function fetchRecommendations(accountId?: string) {
  const id = accountId || DEFAULT_ACCOUNT_ID;
  if (!id) throw new Error("Missing account id");
  const res = await fetch(`${API_BASE_URL}/insights/recommendations?account_id=${id}`);
  return handleJson(res);
}

const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

// no real login yet: each browser gets a random id that keeps its documents separate
function getUserId() {
  let id = localStorage.getItem("userId");
  if (!id) {
    id = crypto.randomUUID().replace(/-/g, "");
    localStorage.setItem("userId", id);
  }
  return id;
}

const headers = () => ({ "X-User-Id": getUserId() });

async function check(res) {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export const listDocs = () => fetch(`${BASE}/documents`, { headers: headers() }).then(check);

export function uploadDoc(file) {
  const form = new FormData();
  form.append("file", file);
  return fetch(`${BASE}/documents`, { method: "POST", body: form, headers: headers() }).then(check);
}

export const deleteDoc = (name) =>
  fetch(`${BASE}/documents/${encodeURIComponent(name)}`, { method: "DELETE", headers: headers() }).then(check);

export const ask = (question) =>
  fetch(`${BASE}/ask`, {
    method: "POST",
    headers: { ...headers(), "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  }).then(check);

// Every page calls the API through here. The address comes from .env.development
const API_URL = import.meta.env.VITE_API_URL;

// Check response.ok and throw an error that carries the status code, so a page can react to 409 and others
function apiError(response, path) {
  const error = new Error(`API error ${response.status} on ${path}`);
  error.status = response.status;
  return error;
}

// GET a path from my API and return the JSON
export async function apiGet(path) {
  const response = await fetch(`${API_URL}${path}`);
  if (!response.ok) {
    throw apiError(response, path);
  }
  return response.json();
}

// POST a JSON body to my API
export async function apiPost(path, body) {
  const response = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw apiError(response, path);
  }
  return response.json();
}

// DELETE a path on my API. answer is 204 with an empty body
export async function apiDelete(path) {
  const response = await fetch(`${API_URL}${path}`, { method: "DELETE" });
  if (!response.ok) {
    throw apiError(response, path);
  }
}

// PUT a JSON body to my API
export async function apiPut(path, body) {
  const response = await fetch(`${API_URL}${path}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw apiError(response, path);
  }
  return response.json();
}
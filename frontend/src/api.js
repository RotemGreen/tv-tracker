import { supabase } from "./supabase";

// Every page calls the API through here. The address comes from .env.development
const API_URL = import.meta.env.VITE_API_URL;

// Make an error that carries the status code, so a page can react to 409, 404 and others
function apiError(response, path) {
  const error = new Error(`API error ${response.status} on ${path}`);
  error.status = response.status;
  return error;
}

// The headers every request needs: my login token, and the JSON type when there's a body
async function makeHeaders(hasBody) {
  const { data } = await supabase.auth.getSession(); // supabase-js refreshes the token if it's about to expire
  const headers = {};
  if (data.session) {
    headers.Authorization = `Bearer ${data.session.access_token}`;
  }
  if (hasBody) {
    headers["Content-Type"] = "application/json";
  }
  return headers;
}

// One place that sends every request to my API and checks the answer
async function request(method, path, body) {
  const hasBody = body !== undefined;
  const response = await fetch(`${API_URL}${path}`, {
    method: method,
    headers: await makeHeaders(hasBody),
    body: hasBody ? JSON.stringify(body) : undefined,
  });
  if (response.status === 401) {
    await supabase.auth.signOut(); // my login isn't valid anymore: App shows the login page
  }
  if (!response.ok) {
    throw apiError(response, path);
  }
  return response;
}

export async function apiGet(path) {
  const response = await request("GET", path);
  return response.json();
}

export async function apiPost(path, body) {
  const response = await request("POST", path, body);
  return response.json();
}

export async function apiPut(path, body) {
  const response = await request("PUT", path, body);
  return response.json();
}

// DELETE answers 204 with no body, so there's no .json() here
export async function apiDelete(path) {
  await request("DELETE", path);
}
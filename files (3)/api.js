/* ================================================================
   DIDS  |  frontend/static/js/api.js
   Central API client — every fetch call goes through here
================================================================ */

const BASE = "http://127.0.0.1:5000/api";

// ── Token & user stored in localStorage ──────────────────────
const Token = {
  get:   ()  => localStorage.getItem("dids_token"),
  set:   t   => localStorage.setItem("dids_token", t),
  clear: ()  => { localStorage.removeItem("dids_token"); localStorage.removeItem("dids_user"); },
};
const User = {
  get:   ()  => { try { return JSON.parse(localStorage.getItem("dids_user")); } catch { return null; } },
  set:   u   => localStorage.setItem("dids_user", JSON.stringify(u)),
};

function isLoggedIn()  { return !!Token.get(); }
function requireLogin(){ if (!isLoggedIn()) window.location.href = "login.html"; }

// ── Base fetch wrapper ────────────────────────────────────────
async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (Token.get()) headers["Authorization"] = `Bearer ${Token.get()}`;
  Object.assign(headers, options.headers || {});

  let res, data;
  try {
    res  = await fetch(BASE + path, { ...options, headers });
    data = await res.json();
  } catch (e) {
    throw new Error("Cannot reach the server. Make sure the backend is running on port 5000.");
  }

  if (res.status === 401) {
    Token.clear();
    window.location.href = "login.html";
    return null;
  }
  if (!res.ok) throw new Error(data.error || `Error ${res.status}`);
  return data;
}

// ── Auth ──────────────────────────────────────────────────────
const Auth = {
  async register(payload) {
    const d = await api("/auth/register", { method: "POST", body: JSON.stringify(payload) });
    if (d?.token) { Token.set(d.token); User.set(d.user); }
    return d;
  },
  async login(username, password) {
    const d = await api("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) });
    if (d?.token) { Token.set(d.token); User.set(d.user); }
    return d;
  },
  async logout() {
    try { await api("/auth/logout", { method: "POST" }); } catch {}
    Token.clear();
    window.location.href = "login.html";
  },
  me: () => api("/auth/me"),
};

// ── Users ─────────────────────────────────────────────────────
const Users = {
  list:       ()         => api("/users"),
  updateRole: (id, role) => api(`/users/${id}/role`, { method: "PUT",    body: JSON.stringify({ role }) }),
  delete:     id         => api(`/users/${id}`,      { method: "DELETE" }),
};

// ── Cases ─────────────────────────────────────────────────────
const Cases = {
  list:         ()           => api("/cases"),
  get:          id           => api(`/cases/${id}`),
  save:         payload      => api("/cases",              { method: "POST", body: JSON.stringify(payload) }),
  updateStatus: (id, status) => api(`/cases/${id}/status`, { method: "PUT",  body: JSON.stringify({ status }) }),
  delete:       id           => api(`/cases/${id}`,        { method: "DELETE" }),
};

// ── Analysis ──────────────────────────────────────────────────
const Analysis = {
  run: payload => api("/analysis/run", { method: "POST", body: JSON.stringify(payload) }),
};

// ── Expose globally ───────────────────────────────────────────
window.DIDS = { Auth, Users, Cases, Analysis, User, isLoggedIn, requireLogin };

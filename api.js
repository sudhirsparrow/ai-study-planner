/**
 * ============================================================
 *  FILE 7: frontend/api.js
 *  PURPOSE: Single shared module for all API communication.
 *           Manages JWT in memory + auth_id in localStorage.
 * ============================================================
 *  USAGE
 *  -----
 *  Import in each HTML page:  <script src="api.js"></script>
 *
 *  KEY FUNCTIONS
 *  -------------
 *  API.init()           – on page load: tries silent re-login via stored auth_id
 *  API.register()       – create account
 *  API.login()          – credential login
 *  API.logout()         – clear tokens, redirect to login
 *  API.get/post/put/del – authenticated fetch wrappers
 *  API.requireAuth()    – redirect to login if not authenticated
 * ============================================================
 */

const API = (() => {
  const BASE = "http://localhost:5000/api";
  let _jwt  = null;       // short-lived JWT (memory only — never localStorage)
  let _user = null;       // { id, name, email }

  // ── token storage ─────────────────────────────────────────────────────────

  function saveAuthId(id)  { localStorage.setItem("auth_id", id); }
  function loadAuthId()    { return localStorage.getItem("auth_id"); }
  function clearAuthId()   { localStorage.removeItem("auth_id"); }

  function setSession(data) {
    _jwt  = data.jwt;
    _user = data.user;
  }

  // ── core fetch ────────────────────────────────────────────────────────────

  async function request(method, path, body) {
    const headers = { "Content-Type": "application/json" };
    if (_jwt) headers["Authorization"] = `Bearer ${_jwt}`;

    const res = await fetch(BASE + path, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });

    const json = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(json.error || `HTTP ${res.status}`);
    return json;
  }

  // ── public API ────────────────────────────────────────────────────────────

  async function init() {
    /**
     * Called on every page load.
     * If an auth_id is stored in localStorage, silently exchange it for a fresh JWT.
     * Returns true if authenticated, false if not.
     */
    const authId = loadAuthId();
    if (!authId) return false;

    try {
      const data = await request("POST", "/auth/validate", { auth_id: authId });
      if (data.valid) {
        setSession(data);
        return true;
      }
    } catch (_) {
      clearAuthId();
    }
    return false;
  }

  async function register(name, email, password) {
    const data = await request("POST", "/auth/register", { name, email, password });
    saveAuthId(data.auth_id);   // persist for silent re-login
    setSession(data);
    return data;
  }

  async function login(email, password) {
    const data = await request("POST", "/auth/login", { email, password });
    saveAuthId(data.auth_id);
    setSession(data);
    return data;
  }

  async function logout() {
    try { await request("POST", "/auth/logout"); } catch (_) {}
    _jwt  = null;
    _user = null;
    clearAuthId();
    window.location.href = "login.html";
  }

  function requireAuth() {
    /** Call at the top of every protected page. Redirects to login if not authed. */
    if (!_jwt) {
      window.location.href = "login.html";
      return false;
    }
    return true;
  }

  function getUser() { return _user; }
  function isLoggedIn() { return !!_jwt; }

  // ── REST shortcuts ────────────────────────────────────────────────────────

  const get  = (path)        => request("GET",    path);
  const post = (path, body)  => request("POST",   path, body);
  const put  = (path, body)  => request("PUT",    path, body);
  const del  = (path)        => request("DELETE", path);

  return { init, register, login, logout, requireAuth, getUser, isLoggedIn, get, post, put, del };
})();

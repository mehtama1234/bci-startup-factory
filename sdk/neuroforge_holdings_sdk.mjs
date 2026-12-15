/**
 * NeuroForge Holdings — Zero-Dependency ESM JavaScript / TypeScript SDK
 * Works in Node.js 18+ and modern browsers (built-in fetch, zero npm deps).
 *
 * Usage:
 *   import { NeuroForgeHoldingsClient } from "./sdk/neuroforge_holdings_sdk.mjs";
 *   const client = new NeuroForgeHoldingsClient("http://127.0.0.1:8380");
 *   const res = await client.callStartup("neuroreg-copilot", "/api/audit/bundle", { device_name: "SpikeLink-1024" });
 */

export class NeuroForgeHoldingsClient {
  constructor(baseUrl = "http://127.0.0.1:8380") {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this._tokens = new Map();
  }

  _prefix(slug) {
    return slug === "fleet-hub" ? "" : `/p/${slug}`;
  }

  async _request(method, path, body = null, token = null) {
    const headers = {};
    if (body !== null) headers["Content-Type"] = "application/json";
    if (token) headers["Authorization"] = `Bearer ${token}`;
    const resp = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers,
      body: body !== null ? JSON.stringify(body) : undefined,
    });
    const text = await resp.text();
    const data = text ? JSON.parse(text) : {};
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status} on ${method} ${path}: ${JSON.stringify(data)}`);
    }
    return data;
  }

  async healthz() {
    return this._request("GET", "/healthz");
  }

  async authenticate(slug = "fleet-hub", { tenantId = "js_sdk_tenant", actor = "dev@neuroforge.io", role = "founder", tier = "pro" } = {}) {
    const res = await this._request("POST", `${this._prefix(slug)}/api/auth/token`, {
      tenant_id: tenantId,
      actor,
      role,
      tier,
    });
    this._tokens.set(slug, res.token);
    return res.token;
  }

  async register(slug, email, password, role = "founder") {
    const res = await this._request("POST", `${this._prefix(slug)}/api/auth/register`, { email, password, role });
    if (res.token) this._tokens.set(slug, res.token);
    return res;
  }

  async login(slug, email, password) {
    const res = await this._request("POST", `${this._prefix(slug)}/api/auth/login`, { email, password });
    if (res.token) this._tokens.set(slug, res.token);
    return res;
  }

  async downloadBytes(slug, apiPath) {
    const tok = await this._ensureToken(slug);
    const clean = apiPath.startsWith("/") ? apiPath : `/${apiPath}`;
    const resp = await fetch(`${this.baseUrl}${this._prefix(slug)}${clean}`, {
      method: "GET",
      headers: { Authorization: `Bearer ${tok}` },
    });
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status} on GET ${clean}: ${await resp.text()}`);
    }
    return new Uint8Array(await resp.arrayBuffer());
  }

  useApiKey(slug, apiKey) {
    this._tokens.set(slug, apiKey);
  }

  async createApiKey(slug, label = "JS SDK Key") {
    const tok = await this._ensureToken(slug);
    return this._request("POST", `${this._prefix(slug)}/api/keys`, { label }, tok);
  }

  async listApiKeys(slug) {
    const tok = await this._ensureToken(slug);
    return this._request("GET", `${this._prefix(slug)}/api/keys`, null, tok);
  }

  async revokeApiKey(slug, keyId) {
    const tok = await this._ensureToken(slug);
    return this._request("DELETE", `${this._prefix(slug)}/api/keys/${keyId}`, null, tok);
  }

  async runHistory(slug) {
    const tok = await this._ensureToken(slug);
    return this._request("GET", `${this._prefix(slug)}/api/runs/history`, null, tok);
  }

  async verifyRun(slug, runId) {
    const tok = await this._ensureToken(slug);
    return this._request("GET", `${this._prefix(slug)}/api/runs/${runId}/verify`, null, tok);
  }

  async createWebhook(slug, url, events = ["run.completed"]) {
    const tok = await this._ensureToken(slug);
    return this._request("POST", `${this._prefix(slug)}/api/webhooks`, { url, events }, tok);
  }

  async testWebhook(slug, webhookId, eventType = "run.completed") {
    const tok = await this._ensureToken(slug);
    return this._request("POST", `${this._prefix(slug)}/api/webhooks/test`, { webhook_id: webhookId, event_type: eventType }, tok);
  }

  async _ensureToken(slug) {
    if (!this._tokens.has(slug)) {
      return this.authenticate(slug);
    }
    return this._tokens.get(slug);
  }

  async listStartups() {
    const tok = await this._ensureToken("fleet-hub");
    return this._request("GET", "/api/fleet/catalog", null, tok);
  }

  async simulateArr({ proCustomersPerProduct = 8, entCustomersPerProduct = 2, grossMarginPct = 84, arrMultiple = 10 } = {}) {
    const tok = await this._ensureToken("fleet-hub");
    return this._request(
      "POST",
      "/api/fleet/simulate-arr",
      {
        pro_customers_per_product: proCustomersPerProduct,
        ent_customers_per_product: entCustomersPerProduct,
        gross_margin_pct: grossMarginPct,
        arr_multiple: arrMultiple,
      },
      tok,
    );
  }

  async opsAudit() {
    const tok = await this._ensureToken("fleet-hub");
    return this._request("GET", "/api/fleet/ops-audit", null, tok);
  }

  async createCheckout(slug, planId, email = "buyer@neuroforge.io") {
    return this._request("POST", `${this._prefix(slug)}/api/billing/checkout`, { plan_id: planId, email });
  }

  async callStartup(slug, apiPath, payload = {}, method = "POST") {
    const tok = await this._ensureToken(slug);
    const clean = apiPath.startsWith("/") ? apiPath : `/${apiPath}`;
    return this._request(method, `${this._prefix(slug)}${clean}`, method === "POST" ? payload : null, tok);
  }
}

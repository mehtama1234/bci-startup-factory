export interface AuthOptions {
  tenantId?: string;
  actor?: string;
  role?: "founder" | "qa_reviewer" | "clinician" | "investor" | "viewer" | "admin";
  tier?: "free" | "pro" | "enterprise";
}

export interface ArrSimOptions {
  proCustomersPerProduct?: number;
  entCustomersPerProduct?: number;
  grossMarginPct?: number;
  arrMultiple?: number;
}

export class NeuroForgeHoldingsClient {
  constructor(baseUrl?: string);
  healthz(): Promise<Record<string, unknown>>;
  authenticate(slug?: string, opts?: AuthOptions): Promise<string>;
  register(slug: string, email: string, password: string, role?: string): Promise<Record<string, unknown>>;
  login(slug: string, email: string, password: string): Promise<Record<string, unknown>>;
  downloadBytes(slug: string, apiPath: string): Promise<Uint8Array>;
  useApiKey(slug: string, apiKey: string): void;
  createApiKey(slug: string, label?: string): Promise<Record<string, unknown>>;
  listApiKeys(slug: string): Promise<{ ok: boolean; keys: Array<Record<string, unknown>> }>;
  revokeApiKey(slug: string, keyId: string): Promise<{ ok: boolean; key_id: string; revoked: boolean }>;
  runHistory(slug: string): Promise<{ ok: boolean; tenant_id: string; count: number; runs: Array<Record<string, unknown>> }>;
  verifyRun(slug: string, runId: string): Promise<{ ok: boolean; integrity_valid: boolean; stored_sha256: string; recomputed_sha256: string }>;
  createWebhook(slug: string, url: string, events?: string[]): Promise<Record<string, unknown>>;
  testWebhook(slug: string, webhookId: string, eventType?: string): Promise<Record<string, unknown>>;
  listStartups(): Promise<{ ok: boolean; fleet_count: number; products: Array<Record<string, unknown>> }>;
  simulateArr(opts?: ArrSimOptions): Promise<Record<string, unknown>>;
  opsAudit(): Promise<{ ok: boolean; verdict: string; services_total: number; audit_sha256: string }>;
  createCheckout(slug: string, planId: string, email?: string): Promise<Record<string, unknown>>;
  callStartup(slug: string, apiPath: string, payload?: Record<string, unknown>, method?: "GET" | "POST"): Promise<Record<string, unknown>>;
}

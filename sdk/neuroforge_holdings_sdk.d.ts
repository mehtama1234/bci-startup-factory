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
  listStartups(): Promise<{ ok: boolean; fleet_count: number; products: Array<Record<string, unknown>> }>;
  simulateArr(opts?: ArrSimOptions): Promise<Record<string, unknown>>;
  opsAudit(): Promise<{ ok: boolean; verdict: string; services_total: number; audit_sha256: string }>;
  createCheckout(slug: string, planId: string, email?: string): Promise<Record<string, unknown>>;
  callStartup(slug: string, apiPath: string, payload?: Record<string, unknown>, method?: "GET" | "POST"): Promise<Record<string, unknown>>;
}

"""Unified Factory Kernel — Layer 1 shared primitives extracted from
startups-landscape/foundry, finance-technology-platform, mystuff,
agentic-enterprise-platform, and ai-platform-mesh.
Zero external dependencies (Python 3 stdlib only, with optional psycopg support).
"""
from .ledger import AuditLedger, LedgerEntry
from .policy import PolicyGate, PolicyRule, GateDecision
from .hitl import HitlQueue, HitlItem
from .shadow import ShadowDiffEngine, ShadowComparison
from .metering import MeteringTracker
from .auth import TenantContext, parse_tenant_context, require_role
from .jwt_auth import issue_token, verify_token, verify_api_key
from .pg_store import PostgresAuditStore, create_audit_ledger
from .llm_provider import LLMProviderClient, LLMResponse
from .billing import BillingEngine, PLANS
from .onboarding import TenantRegistry
from .server import FactoryAppServer, RawResponse, json_response

__all__ = [
    "AuditLedger",
    "LedgerEntry",
    "PostgresAuditStore",
    "create_audit_ledger",
    "PolicyGate",
    "PolicyRule",
    "GateDecision",
    "HitlQueue",
    "HitlItem",
    "ShadowDiffEngine",
    "ShadowComparison",
    "MeteringTracker",
    "TenantContext",
    "parse_tenant_context",
    "require_role",
    "issue_token",
    "verify_token",
    "verify_api_key",
    "LLMProviderClient",
    "LLMResponse",
    "BillingEngine",
    "PLANS",
    "TenantRegistry",
    "FactoryAppServer",
    "RawResponse",
    "json_response",
]

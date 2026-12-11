"""Zero-Dependency OpenAPI 3.1.0 Specification Builder for NeuroForge OS.

Dynamically inspects the live MCP tool registry and gateway endpoints to emit a
standards-compliant OpenAPI 3.1.0 JSON document (pure Python stdlib, zero PyPI deps).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict


def export_openapi_spec(server_url: str = "http://127.0.0.1:8200") -> Dict[str, Any]:
    """Build a complete OpenAPI 3.1.0 specification covering the NeuroForge OS Gateway & all MCP tools."""
    from packages.bci_mcp.server import MCP_TOOL_SPECS

    tool_names = [t["name"] for t in MCP_TOOL_SPECS]
    spec: Dict[str, Any] = {
        "openapi": "3.1.0",
        "info": {
            "title": "NeuroForge OS — End-to-End BCI Startup Factory API",
            "version": "1.0.0",
            "description": (
                "Zero-dependency vertical Brain-Computer Interface (BCI) Startup Factory API "
                "exposing 8 reference startups, 14+ interactive engineering dashboards, and "
                f"{len(tool_names)} fail-closed BCI MCP safety, hardware, clinical, and regulatory tools."
            ),
        },
        "servers": [{"url": server_url, "description": "NeuroForge OS Single-Entry Gateway"}],
        "paths": {
            "/health": {
                "get": {
                    "summary": "Gateway & Fleet Health Check",
                    "responses": {"200": {"description": "Fleet status and tamper-evident audit ledger integrity."}},
                }
            },
            "/bci-ops": {
                "get": {
                    "summary": "Control Tower Fleet Telemetry",
                    "responses": {"200": {"description": "Active startups, DHF readiness, and MCP tool count."}},
                }
            },
            "/bci-ops/matrix": {
                "get": {
                    "summary": "Portfolio Diligence Matrix JSON",
                    "responses": {"200": {"description": "Cross-startup ITR, ICC(2,1), DHF, gross margin, and 524B cyber matrix."}},
                }
            },
            "/bci-ops/advisor": {
                "post": {
                    "summary": "Plain-English BCI Modality & Vision Advisor",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "goal_description": {"type": "string"},
                                        "proposed_name": {"type": "string"},
                                    },
                                    "required": ["goal_description"],
                                }
                            }
                        },
                    },
                    "responses": {"200": {"description": "Recommended modality, NFM, regulatory pathway, and launch vision."}},
                }
            },
            "/bci-ops/launch": {
                "post": {
                    "summary": "Zero-Restart Live BCI Startup Hot-Launcher",
                    "responses": {"200": {"description": "Scaffolds and mounts a live BCI startup in-process."}},
                }
            },
            "/bci-ops/venture-pipeline": {
                "post": {
                    "summary": "7-Stage Autonomous BCI Venture Studio Pipeline",
                    "responses": {"200": {"description": "End-to-end 7-stage venture verification and 14-doc signed Data Room."}},
                }
            },
            "/bci-ops/redteam": {
                "post": {
                    "summary": "8-Attack Adversarial BCI Safety & Security Red-Team Gauntlet",
                    "responses": {"200": {"description": "Fail-closed defense report (8/8 attacks blocked)."}},
                }
            },
            "/mcp/tools": {
                "get": {
                    "summary": f"List All {len(tool_names)} BCI MCP Tools",
                    "responses": {"200": {"description": "Full MCP tool catalog and NFM registry."}},
                }
            },
            "/mcp/call": {
                "post": {
                    "summary": "Invoke Any BCI MCP Tool Over HTTP",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "tool": {"type": "string", "enum": tool_names},
                                        "arguments": {"type": "object"},
                                    },
                                    "required": ["tool"],
                                }
                            }
                        },
                    },
                    "responses": {"200": {"description": "Structured MCP tool verification output."}},
                }
            },
            "/api/openapi.json": {
                "get": {
                    "summary": "OpenAPI 3.1.0 Specification JSON",
                    "responses": {"200": {"description": "This OpenAPI 3.1.0 document."}},
                }
            },
            "/{slug}/api/dataroom.zip": {
                "get": {
                    "summary": "Download 14-Document Signed Investor & FDA Data Room .zip",
                    "parameters": [{"name": "slug", "in": "path", "required": True, "schema": {"type": "string"}}],
                    "responses": {"200": {"description": "Cryptographically signed 14-document .zip archive."}},
                }
            },
        },
        "x-neuroforge-metadata": {
            "mcp_tool_count": len(tool_names),
            "zero_pypi_dependencies": True,
            "truth_in_evidence": "In-silico BCI engineering verification API; not FDA clearance or clinical efficacy proof.",
        },
    }
    spec["x-neuroforge-metadata"]["spec_sha256"] = hashlib.sha256(
        json.dumps(spec, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return spec

import React, { useEffect, useState } from "react";
import { Banner, BoundaryNote, Button, Card, StatusTag } from "@mehtama1234/signal-desk-ui";
import { OPS_MODULES, type OpsModule } from "../data/bciData";

export interface OpsDeskViewProps {
  techMode: boolean;
}

export const OpsDeskView: React.FC<OpsDeskViewProps> = ({ techMode }) => {
  const [selected, setSelected] = useState<OpsModule>(OPS_MODULES[0]);
  const [filter, setFilter] = useState<string>("");
  const [liveOutput, setLiveOutput] = useState<Record<string, unknown> | null>(null);
  const [liveTitle, setLiveTitle] = useState<string>("Select any module or run a live check");
  const [liveError, setLiveError] = useState<string>("");
  const [busy, setBusy] = useState<boolean>(false);

  const visibleModules = OPS_MODULES.filter((m) => {
    const q = filter.trim().toLowerCase();
    if (!q) return true;
    return (
      m.plainTitle.toLowerCase().includes(q) ||
      m.techTitle.toLowerCase().includes(q) ||
      m.route.toLowerCase().includes(q) ||
      m.plainWhat.toLowerCase().includes(q)
    );
  });

  async function callLiveEndpoint(title: string, url: string, method: "GET" | "POST", body?: unknown) {
    setBusy(true);
    setLiveError("");
    setLiveTitle(title);
    try {
      const resp = await fetch(url, {
        method,
        headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
      const data = await resp.json();
      setLiveOutput(data);
      if (!resp.ok || data?.ok === false) {
        const errDetail = data?.error ? String(data.error) : `HTTP ${resp.status}`;
        setLiveError(`Check returned an error (${errDetail}).`);
      }
    } catch {
      setLiveOutput({
        preview_mode: true,
        note: "Static bundle preview — start `python gateway.py` on port 8200 for live backend execution.",
        endpoint: url,
        method,
        request: body ?? null,
      });
      setLiveError("Live gateway unreachable in static preview; showing exact request contract.");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    void callLiveEndpoint("Live Fleet Telemetry (/bci-ops)", "/bci-ops", "GET");
  }, []);

  return (
    <section aria-label="24-Module Operations Desk">
      <div className="bci-section-head">
        <div>
          <p className="bci-kicker">
            {techMode ? "24 /bci-ops/* Control Tower Modules · 188 MCP Tools" : "All 24 safety & planning tools in one place"}
          </p>
          <h1 className="bci-h1">
            {techMode ? (
              <>
                Unified 24-Module Operations Desk &amp; <em>Live MCP Runner</em>
              </>
            ) : (
              <>
                Run any engineering check, <em>read the result in plain words</em>
              </>
            )}
          </h1>
        </div>
        <StatusTag kind="reading" />
      </div>

      {/* Live Quick-Action Endpoint Bar */}
      <div className="bci-plate" style={{ marginTop: 14 }}>
        <div className="bci-actions-row">
          <Button
            variant="primary"
            disabled={busy}
            onClick={() => void callLiveEndpoint("Fleet Telemetry (/bci-ops)", "/bci-ops", "GET")}
          >
            Refresh Fleet Telemetry
          </Button>
          <Button
            variant="secondary"
            disabled={busy}
            onClick={() => void callLiveEndpoint("Portfolio Matrix (/bci-ops/matrix)", "/bci-ops/matrix", "GET")}
          >
            Load 15-Startup Matrix
          </Button>
          <Button
            variant="secondary"
            disabled={busy}
            onClick={() =>
              void callLiveEndpoint("8-Attack Red-Team Gauntlet (/bci-ops/redteam)", "/bci-ops/redteam", "POST", {})
            }
          >
            Run Red-Team Stress Test
          </Button>
          <Button
            variant="secondary"
            disabled={busy}
            onClick={() =>
              void callLiveEndpoint(
                "Multi-Site Privacy Federation (/bci-ops/federation/run)",
                "/bci-ops/federation/run",
                "POST",
                { modality: "ecog", num_sites: 4, rounds: 6, dp_epsilon: 2.0 }
              )
            }
          >
            Run Hospital Privacy Mesh
          </Button>
        </div>

        <div style={{ marginTop: 12 }}>
          <label htmlFor="ops-filter" style={{ display: "block", fontFamily: "var(--font-label)", fontWeight: 600, marginBottom: 4 }}>
            Filter the 24 operations modules
          </label>
          <input
            id="ops-filter"
            type="search"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Search by topic (speech, wireless, hospital, redteam, battery)..."
            style={{
              width: "100%",
              minHeight: 44,
              padding: "8px 12px",
              borderRadius: "var(--radius-inner, 4px)",
              border: "1px solid var(--control-border)",
              background: "var(--field)",
              color: "var(--ink)",
              fontSize: 15,
            }}
          />
        </div>
      </div>

      <div className="bci-grid-cutaway" style={{ marginTop: 16 }}>
        {/* Left: 24-Module Grid */}
        <div className="bci-grid-3">
          {visibleModules.map((mod) => {
            const active = mod.id === selected.id;
            return (
              <div
                key={mod.id}
                className="bci-plate"
                style={{
                  borderTopColor: active ? "var(--rust)" : "var(--ink)",
                  background: active ? "var(--selected-fill)" : "var(--paper)",
                  padding: 14,
                }}
              >
                <p className="bci-mono" style={{ margin: "0 0 4px 0", color: "var(--muted)", fontSize: 12.5 }}>
                  {mod.route}
                </p>
                <h2 style={{ margin: "0 0 6px 0", fontFamily: "var(--font-display)", fontSize: 17 }}>
                  {techMode ? mod.techTitle : mod.plainTitle}
                </h2>
                <p style={{ margin: "0 0 12px 0", fontSize: 14, color: "var(--muted)" }}>{mod.plainWhat}</p>
                <div className="bci-actions-row">
                  <Button
                    variant={active ? "primary" : "secondary"}
                    size="sm"
                    onClick={() => {
                      setSelected(mod);
                      void callLiveEndpoint(`${mod.plainTitle} (${mod.mcpTool})`, "/mcp/call", "POST", {
                        tool: mod.mcpTool,
                        arguments: mod.mcpArgs,
                      });
                    }}
                  >
                    Run Check
                  </Button>
                  <a
                    href={mod.route}
                    style={{
                      display: "inline-flex",
                      alignItems: "center",
                      minHeight: 44,
                      fontFamily: "var(--font-label)",
                      fontWeight: 600,
                      color: "var(--rust-dark)",
                    }}
                  >
                    Open Page →
                  </a>
                </div>
              </div>
            );
          })}
        </div>

        {/* Right: Live Result Inspector */}
        <div className="bci-plate">
          <p className="bci-kicker" style={{ marginBottom: 4 }}>Live Check Receipt</p>
          <h2 className="bci-h2">{liveTitle}</h2>
          <p style={{ margin: "0 0 10px 0", color: "var(--muted)", fontSize: 14.5 }}>
            {techMode ? `MCP Tool: ${selected.mcpTool}` : selected.plainWhat}
          </p>

          {liveError ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              <span className="bci-state bci-state--conflict">CONFLICT · CHECK FAILED</span>
              <Banner kind="warning" title="Endpoint or tool check failed">
                {liveError}
              </Banner>
            </div>
          ) : (
            <span className="bci-state bci-state--verified">
              {busy ? "RUNNING..." : "CHECKED BY COMPUTER"}
            </span>
          )}

          <pre className="bci-pre">
            {JSON.stringify(liveOutput ?? { status: "Ready" }, null, 2)}
          </pre>
        </div>
      </div>

      <BoundaryNote variant="read" title="What was checked">
        Each module button calls the real Python backend MCP tool (`POST /mcp/call`) or `/bci-ops/*` JSON endpoint
        and prints the unaltered SHA-256 verifiable output.
      </BoundaryNote>
    </section>
  );
};

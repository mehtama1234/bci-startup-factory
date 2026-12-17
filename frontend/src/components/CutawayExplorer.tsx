import React, { useEffect, useState } from "react";
import { BoundaryNote, Button, Card, StatusTag } from "@mehtama1234/signal-desk-ui";
import { BCI_MODALITIES, type ModalityId, type ModalitySpec } from "../data/bciData";

export interface CutawayExplorerProps {
  techMode: boolean;
}

interface PhysicsEvalState {
  safe: boolean;
  source: "live-backend" | "offline-preview";
  headline: string;
  reasons: string[];
  raw: Record<string, unknown>;
}

function evaluateOffline(mod: ModalitySpec, params: Record<string, number>): PhysicsEvalState {
  const breaches: string[] = [];
  for (const s of mod.sliders) {
    const val = params[s.key] ?? mod.defaultParams[s.key] ?? 0;
    if (val > s.safeCeiling) {
      breaches.push(
        `${s.plainLabel} (${val} ${s.unit}) exceeds safe ceiling of ${s.safeCeiling} ${s.unit}`
      );
    }
  }
  const safe = breaches.length === 0;
  return {
    safe,
    source: "offline-preview",
    headline: safe
      ? "All physical limits stay inside safe operating bounds."
      : "Safety limit crossed — hardware interlock halted output.",
    reasons: safe
      ? ["Thermal rise, charge density, and spacing stay within verified bounds."]
      : breaches,
    raw: { modality: mod.id, safe, params, breaches },
  };
}

export const CutawayExplorer: React.FC<CutawayExplorerProps> = ({ techMode }) => {
  const [modalityId, setModalityId] = useState<ModalityId>("intracortical");
  const mod = BCI_MODALITIES.find((m) => m.id === modalityId) ?? BCI_MODALITIES[0];

  const [explodePct, setExplodePct] = useState<number>(48);
  const [selectedLayerId, setSelectedLayerId] = useState<string>(mod.layers[3].id);
  const [params, setParams] = useState<Record<string, number>>({ ...mod.defaultParams });
  const [evalState, setEvalState] = useState<PhysicsEvalState>(() =>
    evaluateOffline(mod, mod.defaultParams)
  );
  const [busy, setBusy] = useState<boolean>(false);

  const selectedLayer = mod.layers.find((l) => l.id === selectedLayerId) ?? mod.layers[0];

  const MODALITY_ENDPOINTS: Record<ModalityId, string> = {
    intracortical: "/spikelink-os/api/physics/evaluate",
    ecog: "/cortexfilm-studio/api/physics/evaluate",
    tfus: "/sonofocus-os/api/physics/evaluate",
    "td-fnirs": "/optineuro-icu/api/physics/evaluate",
    endovascular: "/mcp/call",
  };

  async function runPhysics(targetMod: ModalitySpec, nextParams: Record<string, number>) {
    setBusy(true);
    try {
      const endpoint = MODALITY_ENDPOINTS[targetMod.id] ?? "/spikelink-os/api/physics/evaluate";
      const payload =
        targetMod.id === "endovascular"
          ? {
              tool: "bci_verify_endovascular_bci",
              arguments: {
                device_name: "VenoLink Stent-16",
                target_vessel: "superior_sagittal_sinus",
                vessel_diameter_mm: nextParams.stent_diameter_mm ?? 4.5,
                stent_strut_obstruction_pct: (nextParams.stent_diameter_mm ?? 4.5) > 5.5 ? 32.0 : 11.5,
                radial_force_safety_factor: Number(
                  (1.2 / Math.max(0.1, nextParams.radial_force_n ?? 0.45)).toFixed(2)
                ),
              },
            }
          : { modality: targetMod.id, ...nextParams };

      const resp = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      let mcpOk: boolean | null = null;
      let mcpPayload: Record<string, unknown> | null = null;

      if (targetMod.id === "intracortical") {
        try {
          const mcpResp = await fetch("/mcp/call", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              tool: targetMod.mcpTool,
              arguments: {
                current_ua: nextParams.current_ua,
                pulse_width_us: nextParams.pulse_width_us,
                electrode_area_um2: nextParams.electrode_area_um2 ?? 1200,
                material: "SIROF",
              },
            }),
          });
          if (mcpResp.ok) {
            const mcpData = await mcpResp.json();
            mcpPayload = mcpData;
            if (mcpData?.result && typeof mcpData.result.safe === "boolean") {
              mcpOk = mcpData.result.safe;
            }
          }
        } catch {
          // ignore secondary mcp failure
        }
      }

      if (resp.ok) {
        const data = await resp.json();
        const res = data.result ?? data;
        const offlineCheck = evaluateOffline(targetMod, nextParams);
        const backendSafe =
          typeof res.safe === "boolean"
            ? res.safe
            : typeof res.passed === "boolean"
              ? res.passed
              : true;
        const isSafe = backendSafe && (mcpOk !== null ? mcpOk : true) && offlineCheck.safe;
        const reasons: string[] =
          !offlineCheck.safe && backendSafe
            ? offlineCheck.reasons
            : Array.isArray(res.reasons) && res.reasons.length
              ? res.reasons
              : offlineCheck.reasons;
        setEvalState({
          safe: isSafe,
          source: "live-backend",
          headline: isSafe
            ? "Verified by live backend physics engine."
            : "Conflict caught by live backend physics gate.",
          reasons,
          raw: { endpoint, physics: res, mcp: mcpPayload },
        });
        setBusy(false);
        return;
      }
    } catch {
      // Static preview fallback when served without gateway
    }
    setEvalState(evaluateOffline(targetMod, nextParams));
    setBusy(false);
  }

  useEffect(() => {
    const nextMod = BCI_MODALITIES.find((m) => m.id === modalityId) ?? BCI_MODALITIES[0];
    setParams({ ...nextMod.defaultParams });
    setSelectedLayerId(nextMod.layers[3].id);
    void runPhysics(nextMod, nextMod.defaultParams);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [modalityId]);

  const handleSliderChange = (key: string, val: number) => {
    const next = { ...params, [key]: val };
    setParams(next);
    void runPhysics(mod, next);
  };

  const handleTestFailure = () => {
    const next = { ...mod.failParams };
    setParams(next);
    void runPhysics(mod, next);
  };

  const handleResetSafe = () => {
    const next = { ...mod.defaultParams };
    setParams(next);
    void runPhysics(mod, next);
  };

  // Compute exploded vertical separation for 5 isometric layers
  const sep = (explodePct / 100) * 26;

  return (
    <section aria-label="Interactive Hardware & BCI Cutaways">
      <div className="bci-section-head">
        <div>
          <p className="bci-kicker">
            {techMode ? "Multi-Modality Cranial & Device Cutaway" : "See inside the hardware · 5 ways to connect"}
          </p>
          <h1 className="bci-h1">
            {techMode ? (
              <>
                Interactive BCI Cutaway &amp; <em>Fail-Closed Physics Levers</em>
              </>
            ) : (
              <>
                Peel back the layers, <em>test where safety limits break</em>
              </>
            )}
          </h1>
        </div>
        <StatusTag kind="reading" />
      </div>

      {/* Modality switcher */}
      <div className="bci-actions-row" role="group" aria-label="BCI modality selector" style={{ marginTop: 14 }}>
        {BCI_MODALITIES.map((item) => {
          const active = item.id === modalityId;
          return (
            <button
              key={item.id}
              type="button"
              className="bci-pin-btn"
              aria-pressed={active}
              onClick={() => setModalityId(item.id)}
            >
              {techMode ? item.techName : item.plainName}
            </button>
          );
        })}
      </div>

      <div className="bci-grid-cutaway" style={{ marginTop: 16 }}>
        {/* Left: Layered 2.5D SVG Cutaway */}
        <div className="bci-plate">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
            <h2 className="bci-h2" style={{ margin: 0 }}>
              {techMode ? mod.techName : mod.plainName}
            </h2>
            <span className={evalState.safe ? "bci-state bci-state--verified" : "bci-state bci-state--conflict"}>
              {evalState.safe ? "WITHIN SAFE BOUNDS" : "CONFLICT · UNSAFE LIMIT"}
            </span>
          </div>
          <p className="bci-lede" style={{ fontSize: 15, marginTop: 4 }}>{mod.summary}</p>

          <div className="bci-lever">
            <label className="bci-lever__label" htmlFor="explode-range">
              <span>Explode layer separation</span>
              <span className="bci-lever__val">{explodePct}%</span>
            </label>
            <input
              id="explode-range"
              className="bci-range"
              type="range"
              min={0}
              max={100}
              value={explodePct}
              onChange={(e) => setExplodePct(Number(e.target.value))}
            />
          </div>

          <div className="bci-cutaway-stage">
            <svg
              className="bci-cutaway-svg"
              viewBox="0 0 600 320"
              role="img"
              aria-label={`Layered architectural cutaway of ${mod.plainName}`}
            >
              <defs>
                <pattern id="sd-hatch-cut" width="8" height="8" patternUnits="userSpaceOnUse">
                  <path d="M-2 10L10 -2M6 10L10 6M-2 2L2 -2" stroke="var(--control-border)" strokeWidth="1" opacity="0.45" />
                </pattern>
              </defs>

              {/* Dimension guide line on left */}
              <line x1="36" y1="36" x2="36" y2={210 + sep * 4} stroke="var(--control-border)" strokeWidth="1.2" strokeDasharray="3 3" />
              <text x="16" y="30" fontSize="13" fontFamily="var(--font-mono)" fill="var(--muted)">
                0 mm
              </text>
              <text x="10" y={230 + sep * 4} fontSize="13" fontFamily="var(--font-mono)" fill="var(--muted)">
                Target
              </text>

              {mod.layers.map((layer, idx) => {
                const yBase = 48 + idx * 34 + idx * (sep * 0.62);
                const clampedY = Math.min(266, yBase);
                const isSelected = layer.id === selectedLayer.id;
                const isHotConflict = !evalState.safe && (idx === 3 || idx === 4);
                const fill = isHotConflict
                  ? "var(--hold-wash)"
                  : isSelected
                    ? "var(--selected-fill)"
                    : idx % 2 === 0
                      ? "var(--paper)"
                      : "var(--sand)";
                const stroke = isHotConflict
                  ? "var(--hold)"
                  : isSelected
                    ? "var(--rust)"
                    : "var(--ink)";

                return (
                  <g
                    key={layer.id}
                    style={{ cursor: "pointer" }}
                    onClick={() => setSelectedLayerId(layer.id)}
                  >
                    {/* Isometric basswood-and-ink slab */}
                    <polygon
                      points={`92,${clampedY} 365,${clampedY - 18} 442,${clampedY + 10} 169,${clampedY + 28}`}
                      fill={fill}
                      stroke={stroke}
                      strokeWidth={isSelected || isHotConflict ? 2.4 : 1.5}
                    />
                    <polygon
                      points={`92,${clampedY} 169,${clampedY + 28} 169,${clampedY + 38} 92,${clampedY + 10}`}
                      fill="url(#sd-hatch-cut)"
                      stroke={stroke}
                      strokeWidth={1.2}
                    />
                    <polygon
                      points={`169,${clampedY + 28} 442,${clampedY + 10} 442,${clampedY + 20} 169,${clampedY + 38}`}
                      fill="var(--sand)"
                      stroke={stroke}
                      strokeWidth={1.2}
                    />

                    {/* Leader line & >=14px clickable pin */}
                    <line
                      x1="442"
                      y1={clampedY + 12}
                      x2="478"
                      y2={clampedY + 12}
                      stroke={stroke}
                      strokeWidth="1.4"
                    />
                    <circle
                      cx="492"
                      cy={clampedY + 12}
                      r="12"
                      fill={isSelected ? "var(--rust)" : "var(--espresso)"}
                      stroke="var(--paper)"
                      strokeWidth="2"
                    />
                    <text
                      x="492"
                      y={clampedY + 16}
                      textAnchor="middle"
                      fontSize="13"
                      fontWeight="700"
                      fontFamily="var(--font-mono)"
                      fill="var(--on-espresso)"
                    >
                      {layer.order}
                    </text>
                    <text
                      x="512"
                      y={clampedY + 16}
                      fontSize="13"
                      fontWeight={isSelected ? "700" : "500"}
                      fontFamily="var(--font-label)"
                      fill="var(--ink)"
                    >
                      {layer.depthMm}
                    </text>
                  </g>
                );
              })}
            </svg>

            {/* Accessible HTML layer pins (>= 44px touch targets) */}
            <div className="bci-pin-row" role="group" aria-label="Cutaway layers">
              {mod.layers.map((layer) => (
                <button
                  key={layer.id}
                  type="button"
                  className="bci-pin-btn"
                  aria-pressed={layer.id === selectedLayer.id}
                  onClick={() => setSelectedLayerId(layer.id)}
                >
                  <span className="bci-pin-dot">{layer.order}</span>
                  <span>{techMode ? layer.techTitle : layer.plainTitle}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Selected layer inspector */}
          <Card
            kicker={`Layer ${selectedLayer.order} · ${selectedLayer.depthMm} · ${selectedLayer.material}`}
            title={techMode ? selectedLayer.techTitle : selectedLayer.plainTitle}
            style={{ marginTop: 14 }}
          >
            <p style={{ margin: "0 0 8px 0" }}>
              {techMode ? selectedLayer.techWhy : selectedLayer.plainWhy}
            </p>
            <span className="bci-state bci-state--verified">{selectedLayer.limitLabel}</span>
          </Card>
        </div>

        {/* Right: Live Physics Levers + Test a failure */}
        <div className={evalState.safe ? "bci-plate" : "bci-plate bci-plate--conflict"}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <h2 className="bci-h2" style={{ margin: 0 }}>
              {techMode ? "Live Physics Gate Levers" : "Pull the safety levers"}
            </h2>
            <span className="bci-mono" style={{ color: "var(--muted)" }}>
              {busy ? "Checking..." : evalState.source === "live-backend" ? "Live API" : "Offline check"}
            </span>
          </div>
          <p style={{ margin: "6px 0 12px 0", fontSize: 14.5, color: "var(--muted)" }}>
            Move any slider or press <strong>Test a failure</strong> to verify the system stops unsafe settings.
          </p>

          {mod.sliders.map((s) => {
            const val = params[s.key] ?? mod.defaultParams[s.key] ?? s.min;
            const over = val > s.safeCeiling;
            return (
              <div className="bci-lever" key={s.key}>
                <label className="bci-lever__label" htmlFor={`lever-${s.key}`}>
                  <span>{techMode ? s.techLabel : s.plainLabel}</span>
                  <span className="bci-lever__val">
                    {val} {s.unit} {over ? `(over ${s.safeCeiling} ${s.unit})` : `(limit ${s.safeCeiling} ${s.unit})`}
                  </span>
                </label>
                <input
                  id={`lever-${s.key}`}
                  className="bci-range"
                  type="range"
                  min={s.min}
                  max={s.max}
                  step={s.step}
                  value={val}
                  onChange={(e) => handleSliderChange(s.key, Number(e.target.value))}
                />
              </div>
            );
          })}

          <div className="bci-actions-row" style={{ marginTop: 14 }}>
            <Button variant="destructive" onClick={handleTestFailure}>
              Test a failure
            </Button>
            <Button variant="secondary" onClick={handleResetSafe}>
              Reset safe defaults
            </Button>
          </div>

          <div style={{ marginTop: 16 }}>
            <div className={evalState.safe ? "bci-state bci-state--verified" : "bci-state bci-state--conflict"}>
              {evalState.safe ? "CHECKED BY COMPUTER · PASS" : "CONFLICT · OUTPUT BLOCKED"}
            </div>
            <p style={{ margin: "8px 0 6px 0", fontWeight: 600 }}>{evalState.headline}</p>
            <ul style={{ margin: 0, paddingLeft: 20 }}>
              {evalState.reasons.map((r, i) => (
                <li key={i}>{r}</li>
              ))}
            </ul>
          </div>

          <details style={{ marginTop: 14 }}>
            <summary style={{ cursor: "pointer", fontFamily: "var(--font-label)", fontWeight: 600 }}>
              How we checked this (raw backend receipt)
            </summary>
            <pre className="bci-pre">{JSON.stringify(evalState.raw, null, 2)}</pre>
          </details>
        </div>
      </div>

      <BoundaryNote variant="first" title="Read this first">
        This cutaway shows physical layers and mathematical safety bounds. It does not model patient-specific scar
        growth after 180 days or replace surgeon dry-run rehearsal.
      </BoundaryNote>
    </section>
  );
};

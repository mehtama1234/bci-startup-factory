import React, { useEffect, useState } from "react";
import {
  BoundaryNote,
  Button,
  Card,
  StatusTag,
  Table,
  type TableColumn,
} from "@mehtama1234/signal-desk-ui";
import { BarChart } from "@mehtama1234/signal-desk-ui/charts";
import {
  ChartSlide,
  DoesNotShowSlide,
  PrintDocument,
  SlideDeck,
  TitleSlide,
  type DeckSlide,
} from "@mehtama1234/signal-desk-ui/exports";
import { ScopeApproval } from "@mehtama1234/signal-desk-ui/finance";
import { FALLBACK_STARTUPS, SME_ROLES, type StartupRow } from "../data/bciData";

export interface PortfolioViewProps {
  mode: "startups" | "decks";
  techMode: boolean;
  onPrint: () => void;
}

const INITIAL_DECK: DeckSlide[] = [
  {
    id: "title",
    name: "Title",
    notes: "Introduces the 15-startup BCI foundry, separating automated computer safety gates from licensed specialist sign-off.",
  },
  {
    id: "readiness-chart",
    name: "Computer Readiness",
    notes: "Shows DHF engineering readiness across five BCI modalities. Must always travel with its limit slide.",
  },
  {
    id: "readiness-limits",
    name: "What It Does Not Show",
    notes: "Paired limit slide: computer readiness never proves FDA clearance or operating-room clinical safety.",
    pairOf: "readiness-chart",
  },
];

export const PortfolioDecksView: React.FC<PortfolioViewProps> = ({ mode, techMode, onPrint }) => {
  const [rows, setRows] = useState<StartupRow[]>(FALLBACK_STARTUPS);
  const [selectedSlug, setSelectedSlug] = useState<string | null>("spikelink-os");
  const [deck, setDeck] = useState<DeckSlide[]>(INITIAL_DECK);
  const [stamps, setStamps] = useState<Record<string, boolean>>({});
  const [approvalDone, setApprovalDone] = useState<{ head: string; line: string } | null>(null);

  useEffect(() => {
    let active = true;
    fetch("/bci-ops/matrix")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (active && d && Array.isArray(d.matrix) && d.matrix.length > 0) {
          setRows(d.matrix);
        }
      })
      .catch(() => {
        // fallback rows remain active
      });
    return () => {
      active = false;
    };
  }, []);

  const selectedStartup = rows.find((r) => r.slug === selectedSlug) ?? rows[0];
  const stampedCount = Object.values(stamps).filter(Boolean).length;

  const columns: TableColumn<StartupRow>[] = [
    {
      key: "name",
      header: techMode ? "Startup / Slug" : "Startup name",
      primary: true,
      render: (r) => (
        <span>
          <strong>{r.name}</strong>
          {techMode ? <span className="bci-mono"> ({r.slug})</span> : null}
        </span>
      ),
    },
    {
      key: "modality",
      header: "Approach",
      tone: "label",
    },
    {
      key: "dhf_readiness_pct",
      header: techMode ? "DHF %" : "Checklist %",
      align: "end",
      tone: "number",
      sortValue: (r) => r.dhf_readiness_pct,
      render: (r) => `${r.dhf_readiness_pct.toFixed(1)}%`,
    },
    {
      key: "wolpaw_itr_bpm",
      header: techMode ? "Wolpaw ITR" : "Speed (bits/min)",
      align: "end",
      tone: "number",
      sortValue: (r) => r.wolpaw_itr_bpm,
      render: (r) => `${r.wolpaw_itr_bpm.toFixed(1)}`,
    },
    {
      key: "gross_margin_pct",
      header: "Gross margin %",
      align: "end",
      tone: "number",
      sortValue: (r) => r.gross_margin_pct,
      render: (r) => `${r.gross_margin_pct.toFixed(1)}%`,
    },
    {
      key: "fih_months_saved",
      header: "Months saved",
      align: "end",
      tone: "number",
      sortValue: (r) => r.fih_months_saved,
      render: (r) => `${r.fih_months_saved.toFixed(1)} mo`,
    },
    {
      key: "links",
      header: "Open",
      render: (r) => (
        <span className="bci-mono">
          <a href={`/${r.slug}/app`} style={{ color: "var(--rust-dark)" }}>App</a> ·{" "}
          <a href={`/${r.slug}/deck`} style={{ color: "var(--rust-dark)" }}>Deck</a> ·{" "}
          <a href={`/${r.slug}/dossier`} style={{ color: "var(--rust-dark)" }}>Dossier</a>
        </span>
      ),
    },
  ];

  const toggleStamp = (id: string) => {
    setStamps((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  if (mode === "startups") {
    return (
      <section aria-label="15-Startup Portfolio">
        <div className="bci-section-head">
          <div>
            <p className="bci-kicker">
              {techMode ? "15 In-Process BCI Startups · /bci-ops/matrix" : "Compare all 15 brain-interface startups"}
            </p>
            <h1 className="bci-h1">
              {techMode ? (
                <>
                  15-Startup Diligence Matrix &amp; <em>Unit Economics</em>
                </>
              ) : (
                <>
                  Side-by-side safety, speed, <em>and time saved before clinical trials</em>
                </>
              )}
            </h1>
          </div>
          <StatusTag kind="company" />
        </div>

        <div className="bci-plate" style={{ marginTop: 14 }}>
          <BarChart
            title="Engineering checklist readiness across 5 BCI approaches"
            subtitle="Average % of automated design-history checks completed (0 to 100%)"
            unit="%"
            max={100}
            axisTitle="Checklist readiness, %"
            source="NeuroForge OS portfolio matrix"
            textEquivalent="Shows checklist readiness between 84% and 96% across all five BCI approaches."
            bars={[
              { label: "Light cap (TD-fNIRS)", value: 94.9, status: "reading" },
              { label: "Focused sound (tFUS)", value: 92.3, status: "reading" },
              { label: "Thin film (ECoG)", value: 88.3, status: "reading" },
              { label: "Vessel stent (Endovascular)", value: 88.0, status: "reading" },
              { label: "In-brain needles (Intracortical)", value: 88.5, status: "reading" },
            ]}
          />
        </div>

        <div className="bci-plate" style={{ marginTop: 16 }}>
          <Table
            caption="15 active BCI startups, sorted by readiness or speed"
            showCaption
            columns={columns}
            rows={rows}
            rowKey={(r) => r.slug}
            selectable
            selected={selectedSlug}
            onSelect={setSelectedSlug}
            rowNoun={["startup", "startups"]}
          />
        </div>

        <BoundaryNote variant="limit" title="What this table does not show">
          Checklist completion measures automated documentation and physics verification only. Clicking any startup
          opens its live workbench, printable dossier, and 10-slide board deck.
        </BoundaryNote>
      </section>
    );
  }

  return (
    <section aria-label="Printable Decks & Multi-SME Sign-Off">
      <div className="bci-section-head">
        <div>
          <p className="bci-kicker">
            {techMode ? "Exportable 16:9 Deck · PrintDocument · Multi-SME ScopeApproval" : "Board deck, printable handout, and specialist sign-off"}
          </p>
          <h1 className="bci-h1">
            {techMode ? (
              <>
                Printable Dossier Deck &amp; <em>Multi-SME Stamp Seals</em>
              </>
            ) : (
              <>
                Print the executive handout, <em>collect four specialist stamps</em>
              </>
            )}
          </h1>
        </div>
        <div className="bci-actions-row bci-no-print">
          <Button variant="primary" onClick={onPrint}>
            Print Executive Handout
          </Button>
          <StatusTag kind="proposal" />
        </div>
      </div>

      {/* 16:9 Slide Deck */}
      <div className="bci-plate bci-deck-section" style={{ marginTop: 16 }}>
        <SlideDeck
          deck={deck}
          onChange={setDeck}
          render={(id) => {
            if (id === "title") {
              return (
                <TitleSlide
                  alt="Title slide for NeuroForge OS BCI Foundry"
                  area="BCI STARTUP FOUNDRY · OUR READING"
                  title="Can a brain interface prove its safety limits before surgery?"
                  subtitle="188 automated physics, signal, and regulatory gates paired with explicit licensed specialist sign-off."
                  footer="NeuroForge OS · Truth-in-Evidence · In-silico verification only"
                />
              );
            }
            if (id === "readiness-chart") {
              return (
                <ChartSlide
                  alt="Checklist readiness chart across lead startups"
                  claim={`${selectedStartup.name} completes ${selectedStartup.dhf_readiness_pct.toFixed(1)}% of automated design checks`}
                  figure={`${selectedStartup.dhf_readiness_pct.toFixed(1)}%`}
                  figureNote="Automated engineering & DHF rules passed before human specialist review."
                  unit="%"
                  status="reading"
                  source={`NeuroForge OS /${selectedStartup.slug}/api/regulatory/dhf`}
                  bars={[
                    { label: "Physics & heating", value: 100 },
                    { label: "Cyber & software BOM", value: 94 },
                    { label: "Design history checks", value: Math.round(selectedStartup.dhf_readiness_pct) },
                    { label: "Human specialist sign-off", value: null },
                  ]}
                />
              );
            }
            return (
              <DoesNotShowSlide
                alt="What the readiness chart does not show"
                heading="What these computer checks do not show"
                points={[
                  "They do not clear a device for human implantation or replace FDA IDE review.",
                  "The dashed fourth bar ('Human specialist sign-off') stays unrecorded until all 4 roles stamp below.",
                  "Real animal histology and operating-room dry runs must still be run at an accredited lab.",
                ]}
                status="reading"
                note="Paired slide: always travels immediately after the readiness chart."
              />
            );
          }}
        />
      </div>

      {/* Multi-SME Circular Stamp Seals + ScopeApproval */}
      <div className="bci-grid-2" style={{ marginTop: 18 }}>
        <div className="bci-plate">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <h2 className="bci-h2" style={{ margin: 0 }}>Four licensed specialists</h2>
            <span className={stampedCount === SME_ROLES.length ? "bci-state bci-state--verified" : "bci-state bci-state--waiting"}>
              {stampedCount} of {SME_ROLES.length} specialists signed
            </span>
          </div>
          <p style={{ margin: "6px 0 14px 0", fontSize: 14.5, color: "var(--muted)" }}>
            Each specialist verifies a separate physical or legal boundary. Click any seal to stamp or clear it.
          </p>

          <div className="bci-seals-grid">
            {SME_ROLES.map((sme) => {
              const isStamped = Boolean(stamps[sme.id]);
              return (
                <button
                  key={sme.id}
                  type="button"
                  className="bci-seal"
                  data-stamped={isStamped ? "true" : "false"}
                  onClick={() => toggleStamp(sme.id)}
                >
                  <div className="bci-seal__ring">
                    {isStamped ? "STAMPED" : "WAITING"}
                  </div>
                  <strong>{sme.role}</strong>
                  <span style={{ fontSize: 13.5, color: "var(--muted)" }}>
                    {techMode ? sme.techCode : sme.plainCheck}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="bci-plate">
          <ScopeApproval
            title="You are signing this exact engineering package"
            asOf={`${selectedStartup.name} · v4.0 · ${stampedCount} of 4 specialist stamps`}
            facts={[
              { label: "Startup", value: `${selectedStartup.name} (${selectedStartup.modality})` },
              { label: "Automated readiness", value: `${selectedStartup.dhf_readiness_pct.toFixed(1)}% (computer verified)` },
              { label: "Specialist stamps", value: `${stampedCount} of 4 licensed roles` },
              { label: "Boundary", value: "In-silico pre-IDE package only" },
            ]}
            approveLabel={`Record release packet (${stampedCount}/4)`}
            approveOff={
              stampedCount < SME_ROLES.length
                ? `Waiting on ${SME_ROLES.length - stampedCount} specialist stamp(s) on the left before release.`
                : undefined
            }
            onApprove={() =>
              setApprovalDone({
                head: "Release packet recorded in local session",
                line: `${selectedStartup.name} signed by all 4 licensed roles. Export or print the handout below.`,
              })
            }
            askLabel="Request external lab review"
            askSmall="keeps status waiting"
            onAsk={() =>
              setApprovalDone({
                head: "Sent to external test lab queue",
                line: `Status remains waiting on independent bench verification for ${selectedStartup.name}.`,
              })
            }
            onDecline={(reason) =>
              setApprovalDone({
                head: "Packet held by reviewer",
                line: `Reason logged: ${reason}`,
              })
            }
            done={approvalDone ?? undefined}
            ifApprove="Locks the 4 specialist stamps alongside the SHA-256 audit log."
            ifDecline="Holds the package in conflict state until the named defect is fixed."
            boundary="Never grants clinical or FDA clearance."
          />
        </div>
      </div>

      {/* Printable Executive Handout Document */}
      <div className="bci-plate" style={{ marginTop: 18 }}>
        <PrintDocument
          area={techMode ? "NEUROFORGE OS · DHF HANDOUT" : "SIGNAL DESK · EXECUTIVE HANDOUT"}
          title={`${selectedStartup.name} — Safety & Readiness Summary`}
          status="reading"
          sections={[
            {
              heading: "1. What was checked by computer",
              body: `Automated physics and design-history rules reached ${selectedStartup.dhf_readiness_pct.toFixed(1)}% readiness with ${selectedStartup.wolpaw_itr_bpm.toFixed(1)} bits/min simulated communication speed and ${selectedStartup.fih_months_saved.toFixed(1)} months estimated critical-path savings.`,
            },
            {
              heading: "2. What still waits on licensed people",
              body: `${SME_ROLES.length - stampedCount} of ${SME_ROLES.length} independent specialists (Neurosurgeon, Safety Engineer, FDA RA/QA, Clinical IRB) still hold open review seals before any human trial submission.`,
            },
          ]}
          rows={[
            { figure: `${selectedStartup.dhf_readiness_pct.toFixed(1)}%`, what: "Automated DHF checklist completion", tag: "reading" },
            { figure: `${selectedStartup.wolpaw_itr_bpm.toFixed(1)} b/m`, what: "Simulated communication bitrate", tag: "company" },
            { figure: `${stampedCount} / 4`, what: "Specialist review seals stamped", tag: "proposal" },
          ]}
          limits={[
            "Computer safety checks never replace animal tissue testing or human surgical trials.",
            "This handout summarizes in-silico engineering checks, not FDA approval.",
          ]}
          provenance={`bci-startup-factory · ${selectedStartup.slug} · Signal Desk v0.5.0`}
        />
      </div>
    </section>
  );
};

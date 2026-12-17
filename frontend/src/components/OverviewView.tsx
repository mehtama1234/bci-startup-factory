import React from "react";
import {
  OpeningBand,
  StatStrip,
  StepChain,
  BoundaryNote,
  StatusTag,
  Button,
  Card,
} from "@mehtama1234/signal-desk-ui";
import { SankeyFlow } from "@mehtama1234/signal-desk-ui/charts";
import { RevealPair } from "@mehtama1234/signal-desk-ui/story";
import type { RouteKey } from "../data/bciData";

export interface OverviewViewProps {
  techMode: boolean;
  onNavigate: (r: RouteKey) => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({ techMode, onNavigate }) => {
  return (
    <section aria-label="Overview">
      <OpeningBand
        kicker={
          techMode
            ? "NeuroForge OS v4.0 · Computer Safety Checks & Multi-SME Sign-Off"
            : "Brain-Computer Interface Foundry · Plain-English Reading"
        }
        title={
          techMode ? (
            <>
              188 automated physics &amp; regulatory gates, <em>zero human shortcuts</em>
            </>
          ) : (
            <>
              Check whether a brain interface is safe, <em>before touching a lab</em>
            </>
          )
        }
        dek={
          techMode
            ? "Shannon k <= 1.75, Pennes bioheat <= 2.0 C, FDA 524B SBOM, and SHA-256 audit receipts across 15 BCI startups."
            : "Turn a plain brain-interface idea into a safety-checked hardware plan, testable physics model, and printable reviewer dossier."
        }
        value="91.2%"
        condition={
          techMode
            ? "Mean DHF readiness across 15 active startups (in-silico check)"
            : "Average computer safety-check readiness across 15 startup designs"
        }
        tag={<StatusTag kind="reading" />}
        scale={{
          value: 91.2,
          max: 100,
          unit: "%",
          label: "Bar from 0 to 100%, filled to 91.2%",
        }}
        scaleNote="Drawn to scale. Counts automated computer checks only — never human surgeon or FDA approval."
        doesNotEstablish={[
          "FDA 21 CFR 812 IDE clearance or market approval",
          "Animal histology or human operating-room safety",
          "Patient clinical benefit without a hospital trial",
        ]}
        readFirstHref="#overview-boundary"
        readFirstLabel="Read what this does not show"
        headingLevel={1}
      />

      <div className="bci-actions-row bci-no-print" style={{ marginTop: 16 }}>
        <Button variant="primary" onClick={() => onNavigate("cutaways")}>
          Explore 5 BCI Cutaways
        </Button>
        <Button variant="secondary" onClick={() => onNavigate("ops")}>
          Run 24 Operations Modules
        </Button>
        <Button variant="quiet" onClick={() => onNavigate("decks")}>
          Open Printable Deck &amp; Sign-Off
        </Button>
      </div>

      <StatStrip
        label="Key foundry numbers"
        items={[
          {
            value: "15",
            label: techMode ? "In-process BCI StartupApp servers" : "Brain-interface startup blueprints",
            tag: <StatusTag kind="company" />,
          },
          {
            value: "188",
            label: techMode ? "MCP safety, signal & DHF tools" : "Automated physics & safety checks",
            tag: <StatusTag kind="reading" />,
          },
          {
            value: "5",
            label: techMode ? "Hardware modalities (cutaway lab)" : "Ways to read brain signals safely",
            tag: <StatusTag kind="public" />,
          },
          {
            value: "0 / 4",
            label: "Licensed specialists signed yet (waiting)",
            tag: <StatusTag kind="proposal" />,
          },
        ]}
      />

      <StepChain
        title="How an idea becomes a signed engineering dossier"
        showTitle
        steps={[
          {
            title: "Plain idea",
            text: techMode
              ? "Clinical indication + modality selection (intracortical, ECoG, tFUS, TD-fNIRS, endovascular)."
              : "Write what help the patient needs in everyday words.",
            kind: "sourced",
          },
          {
            title: "Safety check",
            text: techMode
              ? "Fail-closed Shannon charge density, Pennes bioheat, ANSI Z136 MPE, and FDA Track 3 checks."
              : "Computer tests heat, electricity, and signal quality automatically.",
            kind: "reading",
          },
          {
            title: "Sealed logbook",
            text: techMode
              ? "SHA-256 hash-chained AuditLedger receipt + signed 14-document Investor Data Room .zip."
              : "Every pass or stop is locked in a tamper-evident receipt.",
            kind: "sourced",
          },
          {
            title: "Human sign-off",
            text: techMode
              ? "Neurosurgeon, Safety Engineer, FDA RA/QA, and Clinical IRB review independently."
              : "Four licensed specialists inspect and stamp their own review.",
            kind: "decides",
          },
          {
            title: "Not established",
            text: "Computer math never clears human trials or replaces animal lab testing.",
            kind: "limit",
          },
        ]}
      />

      <div className="bci-grid-2">
        <div className="bci-plate">
          <SankeyFlow
            title="Where ideas drop off from concept to human trial"
            subtitle="Stages tracked across 15 startup designs"
            source="NeuroForge OS internal portfolio ledger (illustrative workflow counts)"
            scopes={[
              {
                id: "all",
                label: "All 15 startup designs",
                status: "reading",
                stages: [
                  { label: "Idea submitted", count: 15, unit: "designs" },
                  { label: "Safety checks passed", count: 15, unit: "designs" },
                  { label: "Sealed logbook", count: 15, unit: "receipts" },
                  { label: "Human sign-off", count: null, unit: "approvals", atMost: 15 },
                ],
              },
              {
                id: "implant",
                label: "Implanted designs only",
                status: "proposal",
                stages: [
                  { label: "Idea submitted", count: 9, unit: "designs" },
                  { label: "Safety checks passed", count: 9, unit: "designs" },
                  { label: "Sealed logbook", count: 9, unit: "receipts" },
                  { label: "Human sign-off", count: null, unit: "approvals", atMost: 9 },
                ],
              },
            ]}
            twin={{
              title: "Four stages, two scopes",
              intro: "Tap a row to read the count in plain words. The last box stays dashed until licensed people sign.",
              tagText: "Our reading",
              tagNote: "Human approvals are never guessed as zero; they stay dashed until stamped.",
            }}
          />
        </div>

        <div className="bci-plate">
          <RevealPair
            title="Before & after · How safety status is worded"
            before="ALL GREEN · 100% READY FOR CLINICAL TRIAL · SF 1.69x"
            after="Computer checks passed · 69% above minimum safety limit · Waiting on 4 licensed specialists"
            beforeTag="illustrative"
            afterTag="reading"
            beforeTagText="Old jargon"
            afterTagText="Signal Desk wording"
            what={["old jargon", "plain wording"]}
            left={["ALL GREEN", "100% READY", "SF 1.69x"]}
            arrived={["Computer checks passed", "69% above minimum safety limit", "Waiting on 4 licensed specialists"]}
            reason="Green traffic lights hide what still needs human judgement. Plain words name the exact safety margin and who must sign next."
            pairName="safety wording"
            phoneNotes={[
              "Before: hides missing human reviews behind green badges.",
              "After: separates computer checks from human sign-off clearly.",
            ]}
          />
        </div>
      </div>

      <BoundaryNote id="overview-boundary" variant="limit" title="What this does not show">
        All physics calculations, decoder benchmarks, and readiness percentages on this desk are{" "}
        <strong>in-silico engineering checks</strong>. Passing computer checks never proves a device is safe for human
        surgery or cleared by the FDA. Licensed specialists sign separately in the Deck &amp; Sign-Off view.
      </BoundaryNote>
    </section>
  );
};

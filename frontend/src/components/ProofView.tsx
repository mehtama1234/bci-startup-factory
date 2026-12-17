import React from "react";
import { BoundaryNote, Card, StatusTag } from "@mehtama1234/signal-desk-ui";
import {
  AlarmList,
  CheckStrip,
  InspectionChecklist,
  ProcessSchematic,
  SensorTiles,
} from "@mehtama1234/signal-desk-ui/industrial";
import { CheckList, ClaimMark } from "@mehtama1234/signal-desk-ui/finance";
import {
  ABSENCE_LABELS,
  STATUS_LABELS,
  durationInWords,
  shareInWords,
} from "@mehtama1234/signal-desk-ui/words";

export interface ProofViewProps {
  techMode: boolean;
}

export const ProofView: React.FC<ProofViewProps> = ({ techMode }) => {
  return (
    <section aria-label="Benchtop Proof & Field Inspection">
      <div className="bci-section-head">
        <div>
          <p className="bci-kicker">
            {techMode ? "HIL Bench · Randles EIS · Telemetry Watch · Cleanroom DHR" : "Live benchtop proof, alarms, and cleanroom checklist"}
          </p>
          <h1 className="bci-h1">
            {techMode ? (
              <>
                Hardware-in-the-Loop Bench &amp; <em>Evidence Claim Ledger</em>
              </>
            ) : (
              <>
                Verify every sensor, catch every fault, <em>log every bench check</em>
              </>
            )}
          </h1>
        </div>
        <StatusTag kind="reading" />
      </div>

      <Card title="Claim status vocabulary (no green traffic lights)" style={{ marginTop: 14 }}>
        <p style={{ margin: "0 0 8px 0" }}>
          In plain words: <strong>{shareInWords(15, 15, "startup designs")}</strong> pass automated physics gates, and
          a full cleanroom check takes <strong>{durationInWords(75)}</strong>. Status tags on this desk use{" "}
          <strong>{STATUS_LABELS.reading}</strong> and <strong>{ABSENCE_LABELS.notChecked}</strong> — never green lights.
        </p>
        <div className="bci-actions-row">
          <ClaimMark claim="VERIFIED" />
          <ClaimMark claim="OBSERVED" />
          <ClaimMark claim="CONFLICTING" />
          <ClaimMark claim="ABSTAINED" />
        </div>
      </Card>

      <div className="bci-grid-2" style={{ marginTop: 16 }}>
        <div className="bci-plate">
          <ProcessSchematic
            title="Implant-to-decoder safety signal path (example bench setup)"
            blocks={[
              { id: "implant", kind: "tank", name: "Neural Array", x: 16, y: 28, state: "run", level: 92, when: "10:42" },
              { id: "afe", kind: "pump", name: "22nm Amplifier", x: 148, y: 28, state: "run", when: "10:42" },
              { id: "gate", kind: "valve", name: "Thermal Interlock", x: 280, y: 28, state: "run", when: "10:42" },
              {
                id: "temp",
                kind: "tag",
                name: "Tissue Temp",
                x: 412,
                y: 28,
                state: "run",
                reading: { value: "0.9", unit: "C rise", range: "0 - 2.0 C" },
                when: "10:42",
              },
            ]}
            lines={[
              { from: "implant", to: "afe", state: "flow" },
              { from: "afe", to: "gate", state: "flow" },
              { from: "gate", to: "temp", state: "flow" },
            ]}
            flow={["implant", "afe", "gate", "temp"]}
          />
        </div>

        <div className="bci-plate">
          <CheckList
            title="Evidence ledger for SpikeLink-1024"
            tag={<StatusTag kind="reading" />}
            checks={[
              {
                claim: "VERIFIED",
                what: "Shannon stimulation charge limit",
                detail: "k = 0.84, safely below 1.75 limit",
                src: "Physics Gate",
              },
              {
                claim: "VERIFIED",
                what: "Tissue warming under continuous wireless link",
                detail: "0.9 C rise, below 2.0 C limit",
                src: "Pennes Bioheat",
              },
              {
                claim: "OBSERVED",
                what: "Human operating-room targeting accuracy",
                detail: "Awaiting neurosurgeon dry-run log",
                src: "OR Checklist",
              },
            ]}
          />
        </div>
      </div>

      <div className="bci-plate" style={{ marginTop: 16 }}>
        <SensorTiles
          title="Live benchtop sensor readings (illustrative example)"
          readings={[
            {
              id: "eis",
              name: "Electrode impedance (1 kHz)",
              unit: "kOhm",
              values: [11.8, 12.1, 12.0, 12.3, 12.0],
              normal: [8, 25],
              scale: [0, 40],
              at: "10:42",
              example: true,
            },
            {
              id: "sar",
              name: "Wireless RF tissue absorption",
              unit: "W/kg",
              values: [0.42, 0.45, 0.44, 0.43, 0.44],
              normal: [0, 1.6],
              scale: [0, 2.0],
              at: "10:42",
              example: true,
            },
            {
              id: "drift",
              name: "Hermetic seal leak test",
              unit: "atm-cc/s",
              values: [0.2, 0.21, 0.19, 0.2, 0.2],
              normal: [0, 0.5],
              scale: [0, 1.0],
              at: "10:42",
              example: true,
            },
          ]}
        />
      </div>

      <div className="bci-grid-2" style={{ marginTop: 16 }}>
        <div className="bci-plate">
          <AlarmList
            title="Benchtop safety alarms"
            role="Safety Engineer"
            now="10:45"
            alarms={[
              {
                id: "alm-1",
                priority: 1,
                what: "Simulated test fault: inductive coil warming spike",
                where: "Test tank B, thermal probe 2",
                raised: "10:41",
                state: "active",
                example: true,
              },
              {
                id: "alm-2",
                priority: 2,
                what: "Endotoxin sample awaiting accredited lab certificate",
                where: "Cleanroom lot LOT-2026-Q4-001",
                raised: "09:30",
                state: "acknowledged",
                note: "Sample shipped to ISO 17025 lab",
                example: true,
              },
            ]}
          />
        </div>

        <div className="bci-plate">
          <CheckStrip answers={["pass", "pass", "not-checked", "pass"]} />
          <div style={{ marginTop: 12 }}>
            <InspectionChecklist
              asset="SpikeLink-1024 (example lot)"
              check="Pre-shipment bench release · Safety Engineer"
              steps={[
                { id: "s1", question: "No fluid leak around titanium feedthrough seal" },
                {
                  id: "s2",
                  question: "Tissue temperature rise stays below 2.0 C",
                  reading: { unit: "C", limit: 2.0 },
                },
                { id: "s3", question: "Sterilization indicator strip verified by QA" },
              ]}
              initial={{ s1: "pass", s2: "pass", s3: "not-checked" }}
            />
          </div>
        </div>
      </div>

      <BoundaryNote variant="limit" title="What this bench view does not show">
        Sensor tiles and alarm rows shown here marked &ldquo;example&rdquo; illustrate the monitoring interface; real
        lot release requires signed test reports from an accredited ISO 17025 bench facility.
      </BoundaryNote>
    </section>
  );
};

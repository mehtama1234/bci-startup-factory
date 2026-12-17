import React, { useEffect, useState } from "react";
import { Dialog, Footer, ProvenanceLine } from "@mehtama1234/signal-desk-ui";
import type { RouteKey } from "./data/bciData";
import { TopBar } from "./components/TopBar";
import { OverviewView } from "./components/OverviewView";
import { CutawayExplorer } from "./components/CutawayExplorer";
import { OpsDeskView } from "./components/OpsDeskView";
import { PortfolioDecksView } from "./components/PortfolioDecksView";
import { ProofView } from "./components/ProofView";

const VALID_ROUTES: RouteKey[] = ["overview", "cutaways", "ops", "startups", "decks", "proof"];

function parseHashRoute(): RouteKey {
  const raw = window.location.hash.replace(/^#\/?/, "").trim().toLowerCase();
  return (VALID_ROUTES.includes(raw as RouteKey) ? raw : "overview") as RouteKey;
}

function readInitialTheme(): "research-light" | "research-dark" {
  try {
    const saved = localStorage.getItem("sd_theme") || localStorage.getItem("sf_theme");
    if (saved === "research-dark" || saved === "dark") return "research-dark";
  } catch {
    // ignore storage errors
  }
  return "research-light";
}

export const App: React.FC = () => {
  const [route, setRoute] = useState<RouteKey>(() => parseHashRoute());
  const [techMode, setTechMode] = useState<boolean>(false);
  const [theme, setTheme] = useState<"research-light" | "research-dark">(() => readInitialTheme());
  const [helpOpen, setHelpOpen] = useState<boolean>(false);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("sd_theme", theme);
      localStorage.setItem("sf_theme", theme === "research-dark" ? "dark" : "light");
    } catch {
      // ignore storage errors
    }
  }, [theme]);

  useEffect(() => {
    const onHash = () => setRoute(parseHashRoute());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (document.activeElement?.tagName || "").toUpperCase();
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "?" && !e.ctrlKey && !e.metaKey) {
        e.preventDefault();
        setHelpOpen(true);
      } else if (e.key >= "1" && e.key <= "6" && !e.ctrlKey && !e.metaKey && !e.altKey) {
        const next = VALID_ROUTES[Number(e.key) - 1];
        if (next) navigate(next);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const navigate = (next: RouteKey) => {
    setRoute(next);
    if (window.location.hash !== `#${next}`) {
      window.location.hash = `#${next}`;
    }
    window.scrollTo({ top: 0, behavior: "auto" });
  };

  const handlePrint = () => {
    window.print();
  };

  return (
    <>
      <TopBar
        route={route}
        onNavigate={navigate}
        techMode={techMode}
        onToggleTech={() => setTechMode((v) => !v)}
        theme={theme}
        onToggleTheme={() =>
          setTheme((prev) => (prev === "research-dark" ? "research-light" : "research-dark"))
        }
        onPrint={handlePrint}
        onOpenHelp={() => setHelpOpen(true)}
      />

      <main className="bci-main" id="main-content">
        {route === "overview" && <OverviewView techMode={techMode} onNavigate={navigate} />}
        {route === "cutaways" && <CutawayExplorer techMode={techMode} />}
        {route === "ops" && <OpsDeskView techMode={techMode} />}
        {(route === "startups" || route === "decks") && (
          <PortfolioDecksView mode={route} techMode={techMode} onPrint={handlePrint} />
        )}
        {route === "proof" && <ProofView techMode={techMode} />}
      </main>

      <Footer
        name="Signal Desk · BCI Startup Factory"
        homeHref="/"
        description="Plain-English hardware safety checks, layered cranial cutaways, and printable engineering dossiers for 15 brain-interface startups."
        statusNote="In-silico checks only — not FDA clearance"
        columns={[
          {
            heading: "Workbench views",
            links: [
              { label: "Overview", href: "#overview" },
              { label: "Cutaways", href: "#cutaways" },
              { label: "24 Modules", href: "#ops" },
              { label: "Deck & Sign-Off", href: "#decks" },
            ],
          },
          {
            heading: "Gateway links",
            links: [
              { label: "Gateway Home", href: "/" },
              { label: "OpenAPI & MCP", href: "/docs" },
              { label: "15-Startup Matrix", href: "/bci-ops/matrix/ui" },
              { label: "3D Cranial Lab", href: "/bci-ops/3d-model" },
            ],
          },
        ]}
        provenance={
          <ProvenanceLine
            repo="bci-startup-factory"
            commit="signal-desk-v0.5"
            date="2026-12-17"
            onDark
          />
        }
        backToTopHref="#main-content"
      />

      <Dialog
        open={helpOpen}
        title="Visual state key & keyboard shortcuts"
        keepLabel="Keep reading"
        confirmLabel="Switch to warm dark"
        tone="primary"
        onKeep={() => setHelpOpen(false)}
        onConfirm={() => {
          setTheme("research-dark");
          setHelpOpen(false);
        }}
      >
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div className="bci-state bci-state--verified">SOLID INK · Checked automatically by computer</div>
          <div className="bci-state bci-state--waiting">DASHED · Waiting on a licensed specialist</div>
          <div className="bci-state bci-state--conflict">DOUBLE RULE · Safety limit crossed, output stopped</div>
          <p style={{ margin: "6px 0 0 0" }}>
            Shortcuts: press <strong>1</strong>–<strong>6</strong> to jump between views, or <strong>?</strong> to open
            this legend.
          </p>
        </div>
      </Dialog>
    </>
  );
};

export default App;

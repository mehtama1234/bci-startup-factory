import React from "react";
import type { RouteKey } from "../data/bciData";

export interface NavItem {
  key: RouteKey;
  plainLabel: string;
  techLabel: string;
}

export const NAV_ITEMS: NavItem[] = [
  { key: "overview", plainLabel: "Overview", techLabel: "1 · Overview" },
  { key: "cutaways", plainLabel: "Cutaways", techLabel: "2 · Physics" },
  { key: "ops", plainLabel: "24 Modules", techLabel: "3 · 24 Ops" },
  { key: "startups", plainLabel: "15 Startups", techLabel: "4 · Matrix" },
  { key: "decks", plainLabel: "Deck & Sign-Off", techLabel: "5 · DHF" },
  { key: "proof", plainLabel: "Field Proof", techLabel: "6 · Bench" },
];

export interface TopBarProps {
  route: RouteKey;
  onNavigate: (r: RouteKey) => void;
  techMode: boolean;
  onToggleTech: () => void;
  theme: "research-light" | "research-dark";
  onToggleTheme: () => void;
  onPrint: () => void;
  onOpenHelp: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({
  route,
  onNavigate,
  techMode,
  onToggleTech,
  theme,
  onToggleTheme,
  onPrint,
  onOpenHelp,
}) => {
  return (
    <>
      <header className="bci-topbar" aria-label="Primary navigation">
        <a
          className="bci-topbar__brand"
          href="#overview"
          onClick={(e) => {
            e.preventDefault();
            onNavigate("overview");
          }}
        >
          Signal Desk <em>BCI</em>
        </a>

        <nav className="bci-topbar__nav" aria-label="Sections">
          {NAV_ITEMS.map((item) => (
            <a
              key={item.key}
              href={`#${item.key}`}
              className="bci-topbar__link"
              aria-current={route === item.key ? "page" : undefined}
              onClick={(e) => {
                e.preventDefault();
                onNavigate(item.key);
              }}
            >
              {techMode ? item.techLabel : item.plainLabel}
            </a>
          ))}
        </nav>

        <div className="bci-topbar__tools">
          <button
            type="button"
            className="bci-topbar__btn"
            data-sd-jargon
            onClick={onToggleTech}
            title="Switch between plain English and technical codes"
          >
            {techMode ? "Technical codes" : "Plain words"}
          </button>
          <button
            type="button"
            className="bci-topbar__btn"
            data-sd-theme-toggle
            onClick={onToggleTheme}
            title="Switch between archival paper and warm dark mode"
          >
            {theme === "research-dark" ? "Paper light" : "Warm dark"}
          </button>
          <button type="button" className="bci-topbar__btn" onClick={onPrint}>
            Print
          </button>
          <button
            type="button"
            className="bci-topbar__btn bci-topbar__btn--icon"
            onClick={onOpenHelp}
            aria-label="Open visual legend and keyboard shortcuts"
          >
            ?
          </button>
        </div>
      </header>

      <div className="bci-stepstrip">
        <span>
          <strong>
            Step{" "}
            {NAV_ITEMS.findIndex((x) => x.key === route) + 1} of {NAV_ITEMS.length}
          </strong>{" "}
          ·{" "}
          {techMode
            ? "NeuroForge OS v4.0 · 188 MCP Tools · 15 Startups · SHA-256 Audit Chain"
            : "From plain-English brain interface idea to safety-checked blueprint and specialist sign-off"}
        </span>
        <a href="/" style={{ color: "var(--rust-dark)", fontWeight: 600, textDecoration: "none" }}>
          Gateway Home →
        </a>
      </div>

      <nav className="bci-phone-dock" aria-label="Phone navigation">
        {NAV_ITEMS.map((item) => (
          <a
            key={item.key}
            href={`#${item.key}`}
            aria-current={route === item.key ? "page" : undefined}
            onClick={(e) => {
              e.preventDefault();
              onNavigate(item.key);
            }}
          >
            {item.plainLabel}
          </a>
        ))}
      </nav>
    </>
  );
};

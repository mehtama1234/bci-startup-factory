"""Shared Signal Desk Chrome Helpers for NeuroForge OS Gateway & Static HTML Pages.

Provides server-side HTML helpers that inject the self-hosted `@mehtama1234/signal-desk-ui`
assets (`/sd-kit/*`) and gateway adapter chrome (`/ux-kit/sd-gateway.{css,js}`) with:
  - Archival-paper light (`#f3ede2`/`#fbf7f0`/`#2b2622`/`#9a4a22`, zero green)
  - Native Warm Dark Mode (`data-theme="research-dark"` persisted in `localStorage`)
  - Single-line top bar (`<= 50px` desktop, `>= 44px` tap targets, 390px phone-safe)
  - Live `Plain words <-> Technical codes` toggle (`data-sd-jargon`)
  - Interactive SVG BCI cutaway panel + `Test a failure` conflict trigger
  - Clean `@media print` handout formatting

Pure Python stdlib, zero external dependencies.
"""
from __future__ import annotations

import html
import re
from typing import Iterable, Tuple

SD_KIT_HEAD_TAGS = (
    '<link rel="stylesheet" href="/sd-kit/tokens.css" />\n'
    '<link rel="stylesheet" href="/kit/tokens.css" />\n'
    '<link rel="stylesheet" href="/sd-kit/kit-bridge-sd.css" />\n'
    '<link rel="stylesheet" href="/sd-kit/fonts.css" />\n'
    '<link rel="stylesheet" href="/sd-kit/signal-desk-ui.css" />\n'
    '<link rel="stylesheet" href="/ux-kit/sd-gateway.css" />\n'
    '<script defer src="/ux-kit/sd-gateway.js"></script>'
)

DEFAULT_TOPBAR_LINKS: Tuple[Tuple[str, str], ...] = (
    ("/", "Portal"),
    ("/signal-desk-app/", "Signal Desk App"),
    ("/bci-ops/matrix/ui", "15-Startup Matrix"),
    ("/bci-ops/interactive-lab", "Cutaway Lab"),
    ("/docs", "OpenAPI & MCP"),
)

_MODALITY_LAYERS = {
    "intracortical": [
        (1, "Outer skin & wireless coil"),
        (2, "Flush skull bone pocket"),
        (3, "Protective fluid cushion"),
        (4, "Flexible electrode threads"),
        (5, "Movement nerve layer"),
    ],
    "ecog": [
        (1, "Outer skin & magnetic link"),
        (2, "Low-profile skull slot"),
        (3, "Under-dura pocket"),
        (4, "12-micron sensor sheet"),
        (5, "Speech cortex folds"),
    ],
    "tfus": [
        (1, "Headset & acoustic gel"),
        (2, "Temporal bone window"),
        (3, "Fluid sound path"),
        (4, "Steered focal cone"),
        (5, "Deep tremor circuit"),
    ],
}

# Strip dark-navy and green inline hexes when upgrading legacy inline HTML templates
_LEGACY_COLOR_RE = re.compile(
    r"#(?:060a14|080d1a|0b1122|111931|162242|052e16|064e3b|10b981|34d399|6ee7b7|a7f3d0|166534|86efac|16a34a|22c55e|4ade80|15803d|0f172a|1e293b|243257|334155|0284c7|0369a1|38bdf8|7dd3fc)\b",
    re.IGNORECASE,
)

_LEGACY_COLOR_MAP = {
    "#060a14": "#f3ede2",
    "#080d1a": "#f3ede2",
    "#0b1122": "#ece4d5",
    "#111931": "#fbf7f0",
    "#162242": "#ece4d5",
    "#0f172a": "#f3ede2",
    "#1e293b": "#d9cdba",
    "#243257": "#d9cdba",
    "#334155": "#5a5047",
    "#052e16": "#f3ede2",
    "#064e3b": "#ece4d5",
    "#10b981": "#9a4a22",
    "#34d399": "#9a4a22",
    "#6ee7b7": "#3a2e26",
    "#a7f3d0": "#2b2622",
    "#166534": "#9a4a22",
    "#86efac": "#e3b98f",
    "#16a34a": "#9a4a22",
    "#22c55e": "#9a4a22",
    "#4ade80": "#e3b98f",
    "#15803d": "#9a4a22",
    "#0284c7": "#9a4a22",
    "#0369a1": "#6e3214",
    "#38bdf8": "#9a4a22",
    "#7dd3fc": "#6e3214",
}


def sanitize_legacy_colors(html_text: str) -> str:
    """Replace legacy dark-navy, blue, and green hex codes with archival-paper tokens."""
    return _LEGACY_COLOR_RE.sub(
        lambda m: _LEGACY_COLOR_MAP.get(m.group(0).lower(), "#9a4a22"),
        html_text,
    )


def render_topbar(
    active_path: str = "/",
    extra_links: Iterable[Tuple[str, str]] | None = None,
) -> str:
    links = list(DEFAULT_TOPBAR_LINKS)
    if extra_links:
        for href, label in extra_links:
            if all(existing_href != href for existing_href, _ in links):
                links.append((href, label))
    nav_html = "".join(
        f'<a class="sd-gw-link" href="{html.escape(href, quote=True)}"'
        + (' aria-current="page"' if href == active_path else "")
        + f">{html.escape(label)}</a>"
        for href, label in links
    )
    return (
        '<header class="sd-gw-bar sd-gw-no-print" aria-label="Signal Desk navigation">'
        '<a class="sd-gw-brand" href="/">Signal Desk <em>NeuroForge</em></a>'
        f'<nav class="sd-gw-nav" aria-label="Primary">{nav_html}</nav>'
        '<div class="sd-gw-tools">'
        '<button type="button" class="sd-gw-btn" data-sd-jargon>Plain words</button>'
        '<button type="button" class="sd-gw-btn" data-sd-theme-toggle>Warm dark</button>'
        '<button type="button" class="sd-gw-btn" data-sd-print>Print</button>'
        '<button type="button" class="sd-gw-btn" data-sd-help aria-label="Visual state key">?</button>'
        "</div>"
        "</header>"
    )


def render_intro_band(
    *,
    kicker: str = "NeuroForge OS · Plain-English Reading",
    plain_title: str,
    tech_title: str = "",
    plain_summary: str,
    tech_summary: str = "",
    badge_plain: str = "Checked by computer",
    badge_tech: str = "In-Silico Gate",
) -> str:
    tech_t = tech_title or plain_title
    tech_s = tech_summary or plain_summary
    return (
        '<section class="sd-gw-intro">'
        '<div class="sd-gw-intro__top">'
        "<div>"
        f'<p class="sd-gw-kicker">{html.escape(kicker)}</p>'
        f'<h1 class="sd-gw-title" data-plain="{html.escape(plain_title, quote=True)}" '
        f'data-tech="{html.escape(tech_t, quote=True)}">{html.escape(plain_title)}</h1>'
        f'<p class="sd-gw-summary" data-plain="{html.escape(plain_summary, quote=True)}" '
        f'data-tech="{html.escape(tech_s, quote=True)}">{html.escape(plain_summary)}</p>'
        "</div>"
        f'<span class="sd-gw-state sd-gw-state--verified" data-plain="{html.escape(badge_plain, quote=True)}" '
        f'data-tech="{html.escape(badge_tech, quote=True)}">{html.escape(badge_plain)}</span>'
        "</div>"
        "</section>"
    )


def render_sme_strip(
    computer_summary: str = "Automated physics and design-history rules passed",
) -> str:
    return (
        '<section class="sd-gw-sme-strip" aria-label="Specialist review status">'
        f'<div class="sd-gw-sme is-computer"><strong>Checked by computer</strong>{html.escape(computer_summary)}</div>'
        '<div class="sd-gw-sme"><strong>Neurosurgeon</strong>Waiting on OR trajectory sign-off</div>'
        '<div class="sd-gw-sme"><strong>Safety Engineer</strong>Waiting on ISO 17025 bench lab</div>'
        '<div class="sd-gw-sme"><strong>FDA RA / QA</strong>Waiting on Q-Sub &amp; IDE review</div>'
        '<div class="sd-gw-sme"><strong>Clinical IRB</strong>Waiting on human trial consent</div>'
        "</section>"
    )


def render_cutaway_widget(
    *,
    modality: str = "intracortical",
    title: str = "Interactive Cranial & Hardware Cutaway",
    fail_message: str = "Safety limit crossed: tissue warming exceeds 2.0 C limit. Output blocked.",
) -> str:
    mod_key = modality if modality in _MODALITY_LAYERS else "intracortical"
    layers = _MODALITY_LAYERS[mod_key]
    pins_html = "".join(
        f'<button type="button" class="sd-gw-pin" data-sd-pin="{num}" aria-pressed="{"true" if num == 4 else "false"}">'
        f'<span class="sd-gw-pin__num">{num}</span><span>{html.escape(label)}</span></button>'
        for num, label in layers
    )
    return (
        f'<section class="sd-gw-cutaway" data-sd-cutaway data-sd-modality="{html.escape(mod_key, quote=True)}" '
        f'data-sd-selected-layer="4" data-sd-fail-msg="{html.escape(fail_message, quote=True)}">'
        '<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">'
        f'<h2 style="margin:0;font-family:var(--font-display, Fraunces, Georgia, serif);font-size:21px;">{html.escape(title)}</h2>'
        '<span class="sd-gw-state sd-gw-state--verified" data-sd-cutaway-badge>WITHIN SAFE BOUNDS</span>'
        "</div>"
        '<div class="sd-gw-cutaway__grid">'
        '<div class="sd-gw-cutaway__svgwrap">'
        '<svg class="sd-gw-cutaway__svg" viewBox="0 0 540 270" role="img" aria-label="Interactive BCI cutaway layers" data-sd-cutaway-svg></svg>'
        f'<div class="sd-gw-pins">{pins_html}</div>'
        "</div>"
        "<div>"
        '<label style="display:flex;justify-content:space-between;font-family:var(--font-label, sans-serif);font-weight:600;margin-bottom:6px;">'
        '<span>Explode layer separation</span><span data-sd-explode-val>45%</span></label>'
        '<input type="range" min="0" max="100" value="45" data-sd-explode style="width:100%;margin-bottom:12px;" />'
        '<div data-sd-cutaway-info style="background:var(--page);border:1px solid var(--line);border-radius:4px;padding:10px 12px;margin-bottom:12px;font-size:14px;"></div>'
        '<p data-sd-cutaway-msg style="margin:0 0 10px 0;font-size:14px;font-weight:600;">All layers verified within physical safety limits.</p>'
        '<div style="display:flex;flex-wrap:wrap;gap:8px;">'
        '<button type="button" class="sd-gw-action sd-gw-action--fail" data-sd-test-failure>Test a failure</button>'
        '<button type="button" class="sd-gw-action" data-sd-reset-safe>Reset safe defaults</button>'
        "</div>"
        "</div>"
        "</div>"
        "</section>"
    )


def render_boundary_note(
    text: str = "Automated engineering checks are in-silico verification outputs only — never FDA clearance or clinical efficacy.",
) -> str:
    return (
        '<aside class="sd-gw-boundary" aria-label="What this does not show">'
        f"<strong>What this does not show:</strong> {html.escape(text)}"
        "</aside>"
    )


def wrap_gateway_page(
    *,
    title: str,
    body_html: str,
    active_path: str = "/",
    kicker: str = "NeuroForge OS · Signal Desk",
    plain_title: str = "",
    plain_summary: str = "",
    tech_summary: str = "",
    modality: str = "intracortical",
    include_cutaway: bool = True,
    include_sme_strip: bool = True,
    boundary_text: str = "Automated engineering checks are in-silico verification outputs only — never FDA clearance or clinical efficacy.",
) -> str:
    """Render a complete standalone Signal Desk HTML page for gateway routes."""
    parts = [render_topbar(active_path=active_path), '<main class="sd-gw-shell">']
    if plain_title or plain_summary:
        parts.append(
            render_intro_band(
                kicker=kicker,
                plain_title=plain_title or title,
                tech_title=title,
                plain_summary=plain_summary or title,
                tech_summary=tech_summary or plain_summary or title,
            )
        )
    if include_sme_strip:
        parts.append(render_sme_strip())
    if include_cutaway:
        parts.append(render_cutaway_widget(modality=modality))
    parts.append(body_html)
    parts.append(render_boundary_note(boundary_text))
    parts.append("</main>")
    return (
        '<!doctype html>\n<html lang="en" data-theme="research-light">\n<head>\n'
        '<meta charset="utf-8" />\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        f"<title>{html.escape(title)}</title>\n"
        f"{SD_KIT_HEAD_TAGS}\n"
        "</head>\n<body class=\"sd-gw-upgraded\">\n"
        + "\n".join(parts)
        + "\n</body>\n</html>"
    )


def upgrade_inline_html(
    raw_html: str,
    *,
    active_path: str = "/",
    kicker: str = "NeuroForge OS · Plain-English Reading",
    plain_title: str = "",
    plain_summary: str = "",
    tech_summary: str = "",
    modality: str = "intracortical",
    include_cutaway: bool = True,
    include_sme_strip: bool = False,
    boundary_text: str = "Automated checks verify engineering models only — never FDA clearance or human surgical safety.",
) -> str:
    """Upgrade an existing inline HTML page with Signal Desk kit CSS/JS, top bar, cutaway & zero-green tokens."""
    cleaned = sanitize_legacy_colors(raw_html)
    if 'data-theme=' not in cleaned[:240]:
        cleaned = cleaned.replace("<html", '<html data-theme="research-light"', 1)
    if "viewport" not in cleaned[:1000]:
        cleaned = cleaned.replace("<head>", '<head>\n<meta name="viewport" content="width=device-width, initial-scale=1" />', 1)
    if "/ux-kit/sd-gateway.css" not in cleaned:
        cleaned = cleaned.replace("</head>", f"{SD_KIT_HEAD_TAGS}\n</head>", 1)

    chrome_parts = [render_topbar(active_path=active_path), '<div class="sd-gw-shell">']
    if plain_title or plain_summary:
        chrome_parts.append(
            render_intro_band(
                kicker=kicker,
                plain_title=plain_title or "Safety & engineering check",
                plain_summary=plain_summary,
                tech_summary=tech_summary or plain_summary,
            )
        )
    if include_sme_strip:
        chrome_parts.append(render_sme_strip())
    if include_cutaway:
        chrome_parts.append(render_cutaway_widget(modality=modality))
    chrome_parts.append("</div>")

    cleaned = re.sub(
        r"<body([^>]*)>",
        lambda m: f'<body{m.group(1)} class="sd-gw-upgraded">\n' + "\n".join(chrome_parts),
        cleaned,
        count=1,
    )
    if "sd-gw-boundary" not in cleaned:
        cleaned = cleaned.replace(
            "</body>",
            f'<div class="sd-gw-shell">{render_boundary_note(boundary_text)}</div>\n</body>',
            1,
        )
    return cleaned

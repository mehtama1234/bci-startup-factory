"""Move every page onto the house kit (docs/kit). Repeatable; run it after any generator.

    python3 scripts/move_to_kit.py            write the two bridge files and update every page
    python3 scripts/move_to_kit.py --check    change nothing; exit 1 if a bridge file or a page is out of date

What it does
  1. Writes docs/sd-kit/kit-bridge-house.css and docs/sd-kit/kit-bridge-sd.css from docs/kit/tokens.css.
     The kit's colour and font values are read from that file, so a newer kit flows through on the next run.
  2. Pages on the old house kit (they link sd-kit/house-kit/tokens.css): that link is replaced by
     kit/tokens.css followed by sd-kit/kit-bridge-house.css. The bridge keeps every old token name working,
     now with kit values. It also keeps the old file's base element rules: box-sizing, body, headings, links,
     the focus ring. The other house-kit files (components, premium, drawkit and so on) stay linked.
  3. Pages on the Signal Desk tokens (they link sd-kit/tokens.css, an older copy of the kit tokens):
     kit/tokens.css and sd-kit/kit-bridge-sd.css are linked right after that file.
  4. Pages that link neither keep their own inline styles. They are only checked for phone fit
     (see scripts/check_phone_fit.mjs).
  5. Pages in PHONE_FIT get docs/sd-kit/phone-fit.css linked last in the head. It changes no colour, size or
     text; it only lets grids, tables, code and chip rows fit the screen (mostly below 640 px).

Old house-kit names whose meaning differs from the kit's: in the old kit --paper is the page and --card is a
raised sheet; in the kit --page is the page and --paper is a raised sheet. The bridge maps by meaning, not by name.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "docs" / "kit"
SD = ROOT / "docs" / "sd-kit"
OLD_TOKENS = SD / "house-kit" / "tokens.css"
BRIDGE_HOUSE = SD / "kit-bridge-house.css"
BRIDGE_SD = SD / "kit-bridge-sd.css"
SKIP_DIRS = ("docs/kit/", "frontend/node_modules/")

HOUSE_LINK = re.compile(r'<link rel="stylesheet" href="(?P<pre>[^"]*?)sd-kit/house-kit/tokens\.css"\s*/?>')
SD_LINK = re.compile(r'<link rel="stylesheet" href="(?P<pre>[^"]*?)sd-kit/tokens\.css"\s*/?>')


# pages in docs/ whose own layout pushed past 390 px; they get sd-kit/phone-fit.css
PHONE_FIT = [
    "docs/AUDIT_WARROOM.html", "docs/BCI_ALL_CONCEPTS_STARTUPS_5WHYS.html", "docs/BCI_DEVELOPER_MCP_CONSOLE.html",
    "docs/BCI_FIRST_PRINCIPLES_COURSE.html", "docs/BCI_INTELLIGENCE_ATLAS.html", "docs/CODESIGN_V2.html",
    "docs/FOUNDER_LAUNCHPAD.html", "docs/FRONTIER_RADAR.html", "docs/INTERACTIVE_LAB.html", "docs/MCP_EXPLORER.html",
    "docs/WORKSPACE_CLOUD.html",
]


def add_phone_fit(text: str, rel: str) -> str:
    if "sd-kit/phone-fit.css" in text:
        return text
    up = "../" * (len(Path(rel).parts) - 2)
    return text.replace("</head>", f'  <link rel="stylesheet" href="{up}sd-kit/phone-fit.css" />\n</head>', 1)


def parse_block(css: str, selector: str) -> dict[str, str]:
    i = css.index(selector + "{") + len(selector) + 1
    body = css[i:css.index("}", i)]
    out = {}
    for decl in body.split(";"):
        if ":" in decl and decl.strip().startswith("--"):
            k, v = decl.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def kit_values() -> tuple[dict[str, str], dict[str, str]]:
    css = (KIT / "tokens.css").read_text(encoding="utf-8")
    light = parse_block(css, ":root")
    dark = dict(light)
    dark.update(parse_block(css, ':root[data-theme="dark"]'))
    return light, dark


# old house-kit colour name -> kit name with the same meaning
HOUSE_COLOURS = {
    "--paper": "--page", "--card": "--paper", "--sand": "--sand", "--espresso": "--espresso", "--ink": "--ink",
    "--mute": "--muted", "--quiet": "--muted", "--line": "--line", "--line-strong": "--line-strong",
    "--rust": "--rust", "--rust-wash": "--peach-soft", "--on-dark": "--on-espresso",
    "--hatch-line": "--line-strong", "--hatch-ground": "--sand",
    "--face-top": "--paper", "--face-left": "--sand", "--face-right": "--line",
    "--bar": "--espresso", "--on-bar": "--on-espresso", "--on-bar-mute": "--on-espresso-muted",
    "--bar-line": "--espresso-rule", "--side": "--sand", "--wax": "--espresso",
}
# kit names whose old-kit meaning is the same; they must keep the kit value (the old --paper remap must not leak)
KIT_KEEP = ["--page", "--muted", "--peach", "--peach-soft", "--on-espresso", "--on-espresso-muted", "--espresso-rule",
            "--focus", "--link", "--hold", "--hold-wash", "--mark-1", "--mark-2", "--mark-3", "--mark-on",
            "--on-rust", "--rust-dark", "--control-border"]
HOUSE_FONTS = {"--font-read": "var(--font-body)", "--font-ui": "var(--font-label)"}


def decls(d: dict[str, str]) -> str:
    return ";".join(f"{k}:{v}" for k, v in d.items())


def colour_map(vals: dict[str, str]) -> dict[str, str]:
    m = {old: vals[new] for old, new in HOUSE_COLOURS.items() if new in vals}
    return m


def build_house_bridge() -> str:
    light, dark = kit_values()
    old = OLD_TOKENS.read_text(encoding="utf-8")
    root = old[old.index(":root{") + 6:old.index("\n}\n", old.index(":root{"))]
    root = re.sub(r"/\*.*?\*/", "", root, flags=re.S)
    keep = {}
    for decl in root.split(";"):
        decl = decl.strip()
        if not decl.startswith("--") or ":" not in decl:
            continue
        k, v = decl.split(":", 1)
        k = k.strip()
        if k in HOUSE_COLOURS or k in ("--font-display", "--font-read", "--font-ui"):
            continue
        keep[k] = v.strip()
    base = old[old.index("*{box-sizing:border-box}"):].strip()
    lines = [
        "/* Generated by scripts/move_to_kit.py from docs/kit/tokens.css and the old sd-kit/house-kit/tokens.css. Do not edit.",
        "   Linked right after kit/tokens.css on pages that used the old house kit. Every old token name keeps working,",
        "   now with the kit's values (old --paper = the page = kit --page; old --card = a sheet = kit --paper).",
        "   Type, spacing and motion tokens are the old file's own; the base element rules at the end are copied from it. */",
        ":root{color-scheme:light;" + decls(colour_map(light)) + ";" + decls({k: light[k] for k in KIT_KEEP if k in light})
        + ";" + decls(HOUSE_FONTS) + ";" + decls(keep) + "}",
        '@media (prefers-color-scheme:dark){:root:not([data-theme=light]){color-scheme:dark;' + decls(colour_map(dark)) + ";"
        + decls({k: dark[k] for k in KIT_KEEP if k in dark}) + "}}",
        ":root[data-theme=dark]{color-scheme:dark;" + decls(colour_map(dark)) + ";" + decls({k: dark[k] for k in KIT_KEEP if k in dark}) + "}",
        "/* base element rules, kept from the old house-kit tokens.css */",
        base,
        "",
    ]
    return "\n".join(lines)


def build_sd_bridge() -> str:
    light, dark = kit_values()
    colour_keys = [k for k in light if not k.startswith(("--font", "--space", "--radius", "--stroke", "--wrap", "--gutter", "--target", "--measure"))]
    lt = decls({k: light[k] for k in colour_keys})
    dk = decls({k: dark[k] for k in colour_keys})
    return "\n".join([
        "/* Generated by scripts/move_to_kit.py from docs/kit/tokens.css. Do not edit.",
        "   Linked right after kit/tokens.css on pages that use the Signal Desk tokens (sd-kit/tokens.css, an older copy",
        "   of the kit tokens). The Signal Desk themes keep their meaning with the kit's current values:",
        "   research-light and no theme stay light, research-dark is the kit's dark, auto follows the reader's setting. */",
        ':root:not([data-theme]),:root[data-theme="research-light"],[data-theme="research-light"]{color-scheme:light;' + lt + "}",
        ':root[data-theme="research-dark"],[data-theme="research-dark"]{color-scheme:dark;' + dk + "}",
        '@media (prefers-color-scheme:dark){:root[data-theme="auto"],[data-theme="auto"]{color-scheme:dark;' + dk + "}}",
        "",
    ])


def links(pre: str, bridge: str) -> str:
    return (f'<link rel="stylesheet" href="{pre}kit/tokens.css" />\n  '
            f'<link rel="stylesheet" href="{pre}sd-kit/{bridge}" />')


def migrate(text: str) -> str:
    if "sd-kit/kit-bridge-" in text:
        return text
    if HOUSE_LINK.search(text):
        return HOUSE_LINK.sub(lambda m: links(m.group("pre"), "kit-bridge-house.css"), text, count=1)
    if SD_LINK.search(text):
        return SD_LINK.sub(lambda m: m.group(0) + "\n  " + links(m.group("pre"), "kit-bridge-sd.css"), text, count=1)
    return text


def pages() -> list[Path]:
    out = subprocess.check_output(["git", "ls-files", "*.html"], cwd=ROOT, text=True).split()
    out += subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard", "*.html"], cwd=ROOT, text=True).split()
    return [ROOT / p for p in sorted(set(out)) if not p.startswith(SKIP_DIRS)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for path, body in ((BRIDGE_HOUSE, build_house_bridge()), (BRIDGE_SD, build_sd_bridge())):
        if not path.exists() or path.read_text(encoding="utf-8") != body:
            stale.append(path.relative_to(ROOT).as_posix())
            if not a.check:
                path.write_text(body, encoding="utf-8")
    counts = {"house": 0, "sd": 0, "own": 0}
    for p in pages():
        t = p.read_text(encoding="utf-8")
        n = migrate(t)
        rel = p.relative_to(ROOT).as_posix()
        if rel in PHONE_FIT:
            n = add_phone_fit(n, rel)
        kind = "house" if "kit-bridge-house" in n else "sd" if "kit-bridge-sd" in n else "own"
        counts[kind] += 1
        if n != t:
            stale.append(p.relative_to(ROOT).as_posix())
            if not a.check:
                p.write_text(n, encoding="utf-8")
    print(f"pages on the kit via the house bridge: {counts['house']}, via the Signal Desk bridge: {counts['sd']}, own inline styles: {counts['own']}")
    if a.check:
        if stale:
            print(f"[FAIL] {len(stale)} file(s) out of date, run scripts/move_to_kit.py:")
            for s in stale[:40]:
                print("  ", s)
            return 1
        print("[OK] bridges and pages are up to date")
    else:
        print(f"updated {len(stale)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

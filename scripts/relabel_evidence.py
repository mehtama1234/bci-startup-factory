"""Move every evidence label onto the house's five labels (plus Illustrative for drawings with no numbers). Repeatable.

    python3 scripts/relabel_evidence.py            update sources and built pages
    python3 scripts/relabel_evidence.py --check    change nothing; exit 1 if anything is out of date

The house labels: Measured, Simulated, Planning estimate, Assumed, Not known. Illustrative only for a drawing
that shows no numbers. This project used its own three labels (house/bci-labels.txt), mapped by meaning:

    Public record     -> Measured            a number from a public source: a study, a register, a filing
    Our calculation   -> Planning estimate   worked out by our own model or code, never measured
    Teaching picture  -> Illustrative        on a drawing (a figure's label pill, or a drawing script's figure() call)
                      -> Assumed             everywhere else: example prices, money and time figures we chose
    Teaching example  -> Illustrative        (the guard's old default list)
    Planning example  -> Assumed
    Borrowed reference-> Assumed             a number taken on trust from someone else's work

Legend lines that described a drawing and example numbers under one label now name both labels.
Then a figure labelled Illustrative that still shows a number (kit/check_labels.py rules) takes Assumed.
Words other than the labels, numbers and claims are not touched. Lower-case prose ("our calculation") is
left for the plain-words step. Vendored kit folders are left as they are.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PREFIXES = ("docs/kit/", "docs/sd-kit/", "guide/guide_assets/house-kit/", "scripts/relabel_evidence.py")
SUFFIXES = {".html", ".py", ".md", ".txt", ".js", ".mjs", ".json", ".ts", ".tsx", ".css"}

# Legend lines first: where one old label covered a drawing and example numbers, name both new labels.
LEGEND = [
    ("Teaching picture: a drawing or example numbers", "Illustrative: a drawing with no numbers. Assumed: an example number we chose"),
    ("Teaching picture: drawings and example prices", "Illustrative: drawings. Assumed: example prices"),
    ("Teaching picture: the drawing and example prices", "Illustrative: the drawing. Assumed: example prices"),
    ("Teaching picture: drawings and example money", "Illustrative: drawings. Assumed: example money"),
    ("Teaching picture: a drawing or example money", "Illustrative: a drawing. Assumed: example money"),
    ("Teaching picture: drawings and example numbers", "Illustrative: drawings. Assumed: example numbers"),
    ("Teaching picture: a drawing or planned words", "Illustrative: a drawing or planned words"),
    ("Teaching picture: drawings and planned words", "Illustrative: drawings and planned words"),
    ("Teaching picture: sound paths cross", "Illustrative: sound paths cross"),
    ("Teaching picture: a made-up echo", "Illustrative: a made-up echo"),
    ("Teaching picture: shapes are made up", "Illustrative: shapes are made up"),
    ('"Teaching picture" marks drawings only', '"Illustrative" marks drawings only'),
    ("Teaching picture = drawings, example prices", "Illustrative = drawings; Assumed = example prices"),
]
RULES = [
    # a figure's label pill, and the drawing scripts' figure(title, label, ...) calls: a drawing
    (re.compile(r"(data-hk-label>)\s*Teaching (?:picture|example)\s*(<)"), r"\1Illustrative\2"),
    (re.compile(r"(\.figure\([^,()]+,\s*)\"Teaching picture\""), r'\1"Illustrative"'),
    # a drawing described in an attribute (alt, aria-label, title)
    (re.compile(r"Teaching picture: ([^\"<>]*\">)"), r"Illustrative: \1"),
    (re.compile(r"\bTeaching (?:picture|example)\b"), "Assumed"),
    (re.compile(r"\bOur calculation\b"), "Planning estimate"),
    (re.compile(r"\bOUR CALCULATION\b"), "PLANNING ESTIMATE"),
    (re.compile(r"\bPublic record\b"), "Measured"),
    (re.compile(r"\bPUBLIC RECORD\b"), "MEASURED"),
    # a legend row: the Assumed row describes example numbers only (a drawing with no numbers is Illustrative)
    (re.compile(r"(>Assumed</(?:b|span)>(?:<span[^>]*>)?)a drawing or example (numbers|money)"), r"\1example \2"),
    (re.compile(r"\bPlanning example\b"), "Assumed"),
    (re.compile(r"\bBorrowed reference\b"), "Assumed"),
]
LABEL_FILE = "house/bci-labels.txt"
LABELS = ["Measured", "Simulated", "Planning estimate", "Assumed", "Not known", "Illustrative"]


def _checker():
    spec = importlib.util.spec_from_file_location("check_labels", ROOT / "docs" / "kit" / "check_labels.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


CHECK = _checker()
PILL = re.compile(r"(data-hk-label>)\s*Illustrative\s*(<)|(<span class=\"art-chip\">)Illustrative(</span>)|(data-evidence=\")Illustrative(\")")


def fix_figures(text: str) -> str:
    """A figure labelled Illustrative that shows a number takes Assumed (example numbers we chose)."""
    def one(m: re.Match[str]) -> str:
        block = m.group(0)
        if not CHECK.CHIP.search(block) or not CHECK.shows_numbers(block):
            return block
        return PILL.sub(lambda p: (p.group(1) or p.group(3) or p.group(5)) + "Assumed" + (p.group(2) or p.group(4) or p.group(6)), block)
    return CHECK.BLOCK.sub(one, text)


def relabel(rel: str, text: str) -> str:
    if rel == LABEL_FILE:
        return "\n".join(LABELS) + "\n"
    for old, new in LEGEND:
        text = text.replace(old, new)
    for pat, rep in RULES:
        text = pat.sub(rep, text)
    if rel.endswith(".html"):
        text = fix_figures(text)
    return text


def files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    return [f for f in out if f and Path(f).suffix in SUFFIXES and not f.startswith(SKIP_PREFIXES)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    stale = []
    for rel in files():
        p = ROOT / rel
        try:
            old = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        new = relabel(rel, old)
        if new != old:
            stale.append(rel)
            if not a.check:
                p.write_text(new, encoding="utf-8", newline="")
    if a.check:
        if stale:
            print(f"[FAIL] {len(stale)} file(s) still use old labels; run scripts/relabel_evidence.py", *stale[:20], sep="\n  ")
            return 1
        print("[OK] every evidence label is one of the house's labels")
    else:
        print(f"updated {len(stale)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

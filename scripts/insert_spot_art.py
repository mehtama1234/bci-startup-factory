"""Place the hand-drawn spot illustrations (scripts/spot_art.py) across the site.

- White papers and the platform guide: one drawing beside every chapter heading.
- All six master decks: one drawing in the corner of every slide, picked by the slide's topic.
- premium-wow.css: the .sp-* drawing styles.
Idempotent (<!-- pw:spot --> markers in HTML, /* pw:spot-css */ in CSS).

Usage:  python scripts/insert_spot_art.py
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spot_art as A  # noqa: E402
import build_premium_visuals as V  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"

# First matching rule wins. Plain keywords taken from the (already plain-English) headings.
RULES = [
    ("shield", r"hack|privacy|security|protect|fingerprint|hidden (data )?changes|owns your brain data|block"),
    ("implant", r"heat|warm|°c|overheat|leftover charge|charge"),
    ("chip", r"\bchips?\b|recording chip|silicon|calculator"),
    ("capsule", r"mri|seal|survive|body fluid|sealed|removal|taking the device out|upgrad"),
    ("drift", r"signal|brain-reading|software|fade|slips|blur|decod"),
    ("patents", r"patent"),
    ("buyer", r"\bbuy|device makers|acquir|investors"),
    ("money", r"pay|money|billing|medicare|insur|earn|sales|cost|\$|revenue|price"),
    ("factory", r"shar|factor|parts|order them|supply|build that part once|layers the platform"),
    ("lab", r"lab\b|research|only worked|science|physics"),
    ("evidence", r"trial|results|fact|evidence|label|check|test|score|grade"),
    ("home", r"nurse|family|home|living room|morning|patients|promise|working"),
    ("road", r"year|month|wave|route|fda|2026|2030|2031|headed|next|steps|launch|timeline|from .* to"),
    ("skull", r"brain|skull|reach|listen|headband|place|depth|five ways"),
    ("people", r"team|customers|work with us|raising|reader|community|grow"),
    ("hospital", r"hospital|surgery|clinic"),
]


# Hand-picked drawings where keyword matching would choose a weaker fit.
OVERRIDES = {
    "eight rules": "lab", "short version": "evidence", "lab to living room": "home", "earning in three waves": "money",
    "heat, hospital pay": "implant", "where the market is crowded": "buyer", "three waves": "road", "2026 to 2031": "road",
    "years after surgery": "capsule", "million": "people", "7:00": "home", "change every week": "drift",
    "six basic facts": "evidence", "what brain devices fix": "skull", "keep every patient": "home",
    "facts and models": "evidence", "most of every brain device": "factory", "look inside the skull": "skull",
    "four layers": "chip", "stall": "road", "medical idea": "lab", "four sets of tools": "chip",
    "four kinds of reader": "people", "physics allows": "lab",
    "together costs less": "factory", "costly problems": "hospital", "same data we do": "people",
    "one place to design": "factory", "two ways we earn": "money", "hard to copy": "patents",
    "every change": "evidence", "conference": "skull", "seven hard questions": "evidence",
}


def pick(text: str, default: str = "evidence") -> str:
    t = text.lower()
    for k, v in OVERRIDES.items():
        if k in t:
            return v
    for key, pat in RULES:
        if re.search(pat, t):
            return key
    return default


SPOT_PLACE_CSS = """
:where(section, article, div):has(> .pw-h-spot) { position: relative; }
.pw-h-spot { position: absolute; top: 14px; right: 18px; width: 116px; pointer-events: none; }
.pw-h-spot .pw-spot { width: 116px; height: 87px; }
.pw-h-spot ~ h2, .pw-h-spot ~ * h2, .pw-h-spot ~ .wp-chapter-kicker, .pw-h-spot ~ p:first-of-type { padding-right: 132px; }
.pw-h-spot ~ h2 { min-height: 58px; }
@media (max-width: 640px) {
  .pw-h-spot { top: 10px; right: 10px; width: 70px; } .pw-h-spot .pw-spot { width: 70px; height: 53px; }
  .pw-h-spot ~ h2, .pw-h-spot ~ * h2, .pw-h-spot ~ .wp-chapter-kicker, .pw-h-spot ~ p:first-of-type { padding-right: 76px; }
  .pw-h-spot ~ h2 { min-height: 0; }
}
.pw-slide-spot { position: absolute; top: 18px; right: 22px; width: 128px; pointer-events: none; z-index: 1; }
.pw-slide-spot .pw-spot { width: 128px; height: 96px; }
.slide.pw-has-spot { position: relative; }
.slide.pw-has-spot .slide-h, .slide.pw-has-spot .sl-h2 { min-height: 64px; }
.slide.pw-has-spot .slide-kicker, .slide.pw-has-spot .slide-h, .slide.pw-has-spot .sl-kicker, .slide.pw-has-spot .sl-h2, .slide.pw-has-spot .sl-h1 { padding-right: 150px; }
.slide--cover .pw-slide-spot .sp-o, .slide.sl-cover .pw-slide-spot .sp-o { stroke: var(--pw-c100); }
body.grid-mode .pw-slide-spot { width: 72px; top: 10px; right: 10px; } body.grid-mode .pw-slide-spot .pw-spot { width: 72px; height: 54px; }
body.grid-mode .slide.pw-has-spot .slide-h, body.grid-mode .slide.pw-has-spot .slide-kicker { padding-right: 80px; }
@media (max-width: 720px) {
  .pw-slide-spot { position: static; width: 96px; margin: 0 0 6px auto; float: right; }
  .pw-slide-spot .pw-spot { width: 96px; height: 72px; }
  .slide.pw-has-spot .slide-kicker, .slide.pw-has-spot .slide-h, .slide.pw-has-spot .sl-kicker, .slide.pw-has-spot .sl-h2, .slide.pw-has-spot .sl-h1 { padding-right: 0; }
}
@media print { .pw-slide-spot, .pw-h-spot { break-inside: avoid; } }
"""


def write_css() -> None:
    p = DOCS / "sd-kit" / "premium-wow.css"
    t = re.sub(r"\n?/\* pw:spot-css:start \*/.*?/\* pw:spot-css:end \*/\n?", "\n", p.read_text(encoding="utf-8"), flags=re.S).rstrip() + "\n"
    p.write_text(t + "\n/* pw:spot-css:start */" + A.SPOT_CSS + SPOT_PLACE_CSS + "/* pw:spot-css:end */\n", encoding="utf-8")


def _plain(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


HEADING_PAGES = {
    "BCI_ATLAS_WHITEPAPER.html": r'<h2 class="wp-chapter-h"[^>]*>|<h2(?=[ >])[^>]*>',
    "BCI_FIRST_PRINCIPLES_WHITEPAPER.html": r'<h2 class="wp-h2"[^>]*>',
    "NEUROFORGE_WHITEPAPER.html": r'<h2(?=[ >])[^>]*>',
    "BCI_PLATFORM_SOLUTION.html": r'<h2 class="pl-h2"[^>]*>',
}


def place_heading_spots() -> dict:
    out = {}
    for name, open_pat in HEADING_PAGES.items():
        p = DOCS / name
        t = V._strip(p.read_text(encoding="utf-8"), "spot")
        n = [0]
        used = []

        def sub(m):
            inner = m.group(2)
            text = _plain(inner)
            if not text or "'+" in inner or "' +" in inner:
                return m.group(0)
            key = pick(text)
            # avoid the same drawing on two neighbouring chapters
            if used and used[-1] == key:
                alt = pick(re.sub(key, "", text), default="road")
                key = alt if alt != key else ("road" if key != "road" else "evidence")
            used.append(key)
            n[0] += 1
            return V._block("spot", f'<div class="pw-h-spot" aria-hidden="true">{A.spot(key, 132)}</div>') + m.group(0)

        t = re.sub(rf"((?:{open_pat}))(.*?)</h2>", lambda m: sub(m) if True else m.group(0), t, flags=re.S)
        if "premium-wow.css" not in t:
            t = t.replace("</head>", '  <link rel="stylesheet" href="sd-kit/premium-wow.css" />\n</head>', 1)
        p.write_text(t, encoding="utf-8")
        out[name] = n[0]
    return out


DECKS = ["hospital-acquirer-deck.html", "real-world-hard-questions-deck.html", "studio-investor-deck.html",
         "technical-regulatory-deck.html", "platform-fundraising-deck.html", "conference-big-picture-deck.html"]


def deck_script() -> str:
    spots = {k: A.spot(k, 128) for k in A.SPOTS}
    rules = [[k, re.escape(o)] for o, k in OVERRIDES.items()] + [[k, p] for k, p in RULES]
    return ("<script>(function(){var S=" + json.dumps(spots) + ",R=" + json.dumps(rules) + ";"
            "function pick(t){t=t.toLowerCase();for(var i=0;i<R.length;i++){if(new RegExp(R[i][1]).test(t))return R[i][0];}return 'evidence';}"
            "function run(){var last='';document.querySelectorAll('.slide').forEach(function(s){if(s.querySelector('.pw-slide-spot'))return;"
            "var h=s.querySelector('h1,h2');if(!h)return;var k=pick(h.textContent||'');if(k===last){k=pick((h.textContent||'').toLowerCase().replace(new RegExp(R.filter(function(r){return r[0]===k;})[0][1],'g'),''));if(k===last)k=(k==='road'?'evidence':'road');}last=k;"
            "var d=document.createElement('div');d.className='pw-slide-spot';d.setAttribute('aria-hidden','true');d.innerHTML=S[k];s.insertBefore(d,s.firstChild);s.classList.add('pw-has-spot');});}"
            "if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',function(){setTimeout(run,0);});else setTimeout(run,0);})();</script>")


def place_deck_spots() -> int:
    js = deck_script()
    for name in DECKS:
        p = DOCS / "decks" / name
        t = V._strip(p.read_text(encoding="utf-8"), "spot-js")
        if "premium-wow.css" not in t:
            t = t.replace("</head>", '  <link rel="stylesheet" href="../sd-kit/premium-wow.css" />\n</head>', 1)
        k = t.rindex("</body>")
        t = t[:k].rstrip() + "\n" + V._block("spot-js", js) + "\n" + t[k:]
        p.write_text(t, encoding="utf-8")
    return len(DECKS)


def main() -> int:
    write_css()
    res = {"heading_spots": place_heading_spots(), "decks_with_slide_spots": place_deck_spots()}
    print(json.dumps({"status": "PASS", **res}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

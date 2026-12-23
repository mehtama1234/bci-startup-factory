"""Hand-drawn spot illustrations and icons for the Sense.Silicon coffee & cream system.

Every drawing is inline SVG coloured only through CSS classes (see .sp-* in premium-wow.css), so the
art follows light and dark mode. Style rules: 2.5D three-quarter view, espresso outline 1.6px with round
joins, three cream/latte fills, a soft ground shadow, at most one small rust detail per drawing.
"""
from __future__ import annotations

from html import escape

# --------------------------------------------------------------------------------------
# Spot illustrations (viewBox 0 0 160 120)
# --------------------------------------------------------------------------------------
SH = '<ellipse class="sp-sh" cx="80" cy="108" rx="58" ry="7"/>'

SPOTS = {
"skull": ("Layers between a sensor and the brain", SH + """
<path class="sp-f2 sp-o" d="M28 98 C22 58 44 22 80 20 C116 22 138 58 132 98 Z"/>
<path class="sp-f3 sp-o" d="M36 98 C32 64 50 32 80 30 C110 32 128 64 124 98 Z"/>
<path class="sp-f1 sp-o" d="M46 98 C44 70 58 44 80 42 C102 44 116 70 114 98 Z"/>
<path class="sp-l" d="M58 86 C62 76 70 80 72 70 M80 92 C80 80 90 82 88 66 M98 88 C96 76 104 74 102 62 M64 62 C70 56 78 60 82 54"/>
<rect class="sp-d sp-o" x="74" y="10" width="12" height="7" rx="2"/>
<path class="sp-o" d="M80 17 L80 22"/>
<rect class="sp-f4 sp-o" x="74" y="36" width="12" height="4" rx="1"/>
<path class="sp-r-s" d="M80 50 L80 60"/><circle class="sp-r" cx="80" cy="62" r="3"/>
<path class="sp-hatch" d="M30 90 l6 -6 M29 80 l6 -6 M31 70 l6 -6"/>"""),
"implant": ("A sealed coin-sized implant warming tissue", SH + """
<ellipse class="sp-f3 sp-o" cx="80" cy="78" rx="44" ry="16"/>
<path class="sp-f2 sp-o" d="M36 66 L36 78 A44 16 0 0 0 124 78 L124 66"/>
<ellipse class="sp-f1 sp-o" cx="80" cy="66" rx="44" ry="16"/>
<path class="sp-f4 sp-o" d="M64 60 L80 54 L96 60 L80 66 Z"/>
<path class="sp-o" d="M68 62 L60 70 M92 62 L100 70 M80 66 L80 74"/>
<path class="sp-l" d="M50 64 C54 60 58 60 62 62 M98 70 C102 68 106 68 110 70"/>
<path class="sp-r-s" d="M66 40 C62 34 70 30 66 22 M80 38 C76 32 84 28 80 18 M94 40 C90 34 98 30 94 22"/>"""),
"hospital": ("A hospital bed with a monitor", SH + """
<path class="sp-f3 sp-o" d="M26 86 L96 98 L134 80 L64 70 Z"/>
<path class="sp-f2 sp-o" d="M26 86 L26 94 L96 106 L96 98 Z"/><path class="sp-f4 sp-o" d="M96 98 L96 106 L134 88 L134 80 Z"/>
<path class="sp-f1 sp-o" d="M40 80 L92 89 L120 76 L68 68 Z"/>
<path class="sp-f2 sp-o" d="M36 78 C34 70 46 66 54 70 L58 76 Z"/>
<path class="sp-o sp-f3" d="M26 86 L26 56 L34 52 L34 82"/>
<rect class="sp-d sp-o" x="104" y="22" width="34" height="24" rx="3"/>
<path class="sp-lc" d="M108 36 L114 36 L117 28 L121 42 L124 34 L134 34"/>
<path class="sp-o" d="M121 46 L121 74"/><circle class="sp-r" cx="132" cy="27" r="2"/>"""),
"home": ("A calm living room with a tablet", SH + """
<path class="sp-f2 sp-o" d="M34 70 C34 54 46 50 60 52 L92 56 C104 58 108 66 106 76 L106 92 L34 86 Z"/>
<path class="sp-f3 sp-o" d="M40 72 L100 78 L100 92 L40 86 Z"/>
<path class="sp-f1 sp-o" d="M28 66 C22 66 22 90 28 92 L40 94 L40 70 Z"/><path class="sp-f1 sp-o" d="M100 76 L112 78 C118 80 118 98 112 100 L100 98 Z"/>
<path class="sp-o" d="M38 94 L36 104 M104 100 L104 108"/>
<path class="sp-o" d="M128 104 L128 40"/><path class="sp-f4 sp-o" d="M116 40 L140 40 L134 24 L122 24 Z"/>
<path class="sp-glow" d="M118 44 L110 74 L146 74 L138 44 Z"/>
<rect class="sp-d sp-o" x="60" y="60" width="22" height="15" rx="2" transform="rotate(-8 71 67)"/>
<circle class="sp-r" cx="71" cy="67" r="2"/>"""),
"money": ("Payment moving to a hospital", SH + """
<path class="sp-f2 sp-o" d="M92 40 L132 32 L132 98 L92 104 Z"/><path class="sp-f3 sp-o" d="M72 36 L92 40 L92 104 L72 98 Z"/>
<path class="sp-f1 sp-o" d="M72 36 L112 28 L132 32 L92 40 Z"/>
<path class="sp-l" d="M100 52 l8 -1.5 M116 49 l8 -1.5 M100 66 l8 -1.5 M116 63 l8 -1.5 M100 80 l8 -1.5 M116 77 l8 -1.5"/>
<path class="sp-f1 sp-o" d="M108 104 L108 90 L118 88 L118 102"/>
<path class="sp-o" d="M110 36 l0 -8 m-4 4 l8 0"/>
<g><ellipse class="sp-f4 sp-o" cx="40" cy="98" rx="16" ry="5"/><ellipse class="sp-f3 sp-o" cx="40" cy="92" rx="16" ry="5"/><ellipse class="sp-f4 sp-o" cx="40" cy="86" rx="16" ry="5"/><ellipse class="sp-f1 sp-o" cx="40" cy="80" rx="16" ry="5"/></g>
<path class="sp-r-s" d="M46 62 C54 48 64 46 72 50"/><path class="sp-r" d="M68 44 L74 50 L66 54 Z"/>"""),
"road": ("A timeline road with milestone flags", SH + """
<path class="sp-f2 sp-o" d="M16 102 C50 90 60 80 70 66 C80 52 104 44 146 40 L148 50 C112 54 92 62 84 72 C74 86 62 98 40 108 Z"/>
<path class="sp-dash" d="M28 104 C56 94 66 84 76 70 C86 56 108 50 146 45"/>
<path class="sp-o" d="M44 96 L44 70"/><path class="sp-f4 sp-o" d="M44 70 L58 74 L44 78 Z"/>
<path class="sp-o" d="M86 64 L86 36"/><path class="sp-f3 sp-o" d="M86 36 L100 40 L86 44 Z"/>
<path class="sp-o" d="M130 46 L130 14"/><path class="sp-r sp-o" d="M130 14 L144 18 L130 22 Z"/>
<circle class="sp-f1 sp-o" cx="44" cy="96" r="3"/><circle class="sp-f1 sp-o" cx="86" cy="64" r="3"/><circle class="sp-f1 sp-o" cx="130" cy="46" r="3"/>"""),
"shield": ("A shield that blocks unknown radio signals", SH + """
<path class="sp-f2 sp-o" d="M80 16 L118 28 C118 66 104 90 80 102 C56 90 42 66 42 28 Z"/>
<path class="sp-f1 sp-o" d="M80 26 L108 35 C108 64 98 82 80 92 Z"/>
<rect class="sp-d sp-o" x="68" y="52" width="24" height="20" rx="3"/>
<path class="sp-o" d="M72 52 L72 46 C72 36 88 36 88 46 L88 52"/><circle class="sp-r" cx="80" cy="61" r="2.6"/><path class="sp-lc" d="M80 63 L80 67"/>
<path class="sp-l" d="M20 46 C16 52 16 60 20 66 M28 50 C26 54 26 58 28 62 M140 46 C144 52 144 60 140 66 M132 50 C134 54 134 58 132 62"/>"""),
"capsule": ("A sealed titanium capsule inside MRI rings", SH + """
<ellipse class="sp-ring" cx="80" cy="64" rx="62" ry="22"/><ellipse class="sp-ring" cx="80" cy="64" rx="48" ry="16"/>
<path class="sp-f3 sp-o" d="M50 56 L110 56 C122 56 122 76 110 76 L50 76 C38 76 38 56 50 56 Z"/>
<path class="sp-f1 sp-o" d="M50 56 L110 56 C118 56 120 62 118 66 L42 66 C40 62 42 56 50 56 Z"/>
<path class="sp-o" d="M80 56 L80 76"/><rect class="sp-f4 sp-o" x="56" y="61" width="16" height="9" rx="2"/>
<path class="sp-l" d="M90 62 L106 62 M90 70 L102 70"/><circle class="sp-r" cx="112" cy="66" r="2"/>
<path class="sp-hatch" d="M48 82 l4 4 M60 84 l4 4 M100 84 l4 4 M112 82 l4 4"/>"""),
"drift": ("A brain signal fading over the weeks", SH + """
<rect class="sp-f1 sp-o" x="18" y="22" width="124" height="76" rx="6"/>
<path class="sp-grid" d="M18 46 L142 46 M18 72 L142 72 M50 22 L50 98 M80 22 L80 98 M110 22 L110 98"/>
<path class="sp-w1" d="M22 60 L28 60 L31 40 L35 80 L38 52 L42 60 L48 60"/>
<path class="sp-w2" d="M52 60 L58 60 L61 46 L65 74 L68 54 L72 60 L78 60"/>
<path class="sp-w3" d="M82 60 L88 60 L91 52 L95 68 L98 56 L102 60 L108 60"/>
<path class="sp-r-s" d="M112 60 L118 60 L121 57 L125 63 L128 59 L132 60 L138 60"/>
<path class="sp-lab" d="M30 92 l8 0 M60 92 l8 0 M90 92 l8 0 M120 92 l8 0"/>"""),
"patents": ("Stacked patent documents with a seal", SH + """
<path class="sp-f3 sp-o" d="M44 30 L104 22 L114 92 L54 100 Z"/>
<path class="sp-f2 sp-o" d="M38 34 L98 28 L104 98 L44 104 Z"/>
<path class="sp-f1 sp-o" d="M34 38 L94 34 L96 102 L36 106 Z"/>
<path class="sp-l" d="M44 50 L84 48 M44 58 L84 56 M44 66 L76 64 M44 74 L82 72 M44 82 L70 81"/>
<circle class="sp-f4 sp-o" cx="104" cy="84" r="14"/><circle class="sp-o" cx="104" cy="84" r="9" style="fill:none"/>
<path class="sp-r sp-o" d="M96 96 L92 112 L100 106 L104 114 L106 98 Z"/>"""),
"factory": ("One shared factory supplying three companies", SH + """
<path class="sp-f2 sp-o" d="M20 92 L20 56 L40 46 L40 58 L60 48 L60 60 L80 50 L80 92 Z"/>
<path class="sp-f3 sp-o" d="M80 50 L96 56 L96 98 L80 92 Z"/>
<path class="sp-o sp-f4" d="M30 50 L30 30 L38 28 L38 48"/><path class="sp-l" d="M34 24 C30 18 38 14 34 8"/>
<path class="sp-l" d="M28 70 l8 -4 M44 62 l8 -4 M60 70 l8 -4"/>
<path class="sp-dash" d="M96 74 C110 74 112 40 124 38 M96 78 L124 70 M96 82 C110 84 112 100 124 100"/>
<path class="sp-f1 sp-o" d="M124 32 L138 28 L146 32 L132 36 Z M124 32 L124 44 L132 48 L132 36 Z"/><path class="sp-f3 sp-o" d="M132 36 L146 32 L146 44 L132 48 Z"/>
<path class="sp-f1 sp-o" d="M124 64 L138 60 L146 64 L132 68 Z M124 64 L124 76 L132 80 L132 68 Z"/><path class="sp-f3 sp-o" d="M132 68 L146 64 L146 76 L132 80 Z"/>
<path class="sp-f1 sp-o" d="M124 94 L138 90 L146 94 L132 98 Z M124 94 L124 106 L132 110 L132 98 Z"/><path class="sp-r sp-o" d="M132 98 L146 94 L146 106 L132 110 Z"/>"""),
"lab": ("A lab flask beside a patient", SH + """
<path class="sp-f1 sp-o" d="M38 22 L58 22 M42 22 L42 50 L24 94 C22 100 26 104 32 104 L64 104 C70 104 74 100 72 94 L54 50 L54 22"/>
<path class="sp-f4 sp-o" d="M30 82 L66 82 L72 94 C74 100 70 104 64 104 L32 104 C26 104 22 100 24 94 Z"/>
<circle class="sp-f1 sp-o" cx="42" cy="92" r="3"/><circle class="sp-f1 sp-o" cx="54" cy="88" r="2"/>
<path class="sp-dash" d="M78 70 L96 70"/><path class="sp-r" d="M94 65 L101 70 L94 75 Z"/>
<circle class="sp-f2 sp-o" cx="124" cy="40" r="12"/>
<path class="sp-f3 sp-o" d="M104 104 C104 72 112 58 124 58 C136 58 144 72 144 104 Z"/>
<path class="sp-l" d="M116 76 C120 80 128 80 132 76"/>"""),
"evidence": ("A magnifying glass over evidence bars", SH + """
<path class="sp-o" d="M20 100 L140 100"/>
<rect class="sp-f4 sp-o" x="28" y="66" width="14" height="34"/><rect class="sp-f3 sp-o" x="50" y="52" width="14" height="48"/>
<rect class="sp-f2 sp-o" x="72" y="74" width="14" height="26"/><rect class="sp-d sp-o" x="94" y="40" width="14" height="60"/>
<circle class="sp-glass sp-o" cx="92" cy="44" r="22"/><path class="sp-o sp-thick" d="M108 60 L128 82"/>
<path class="sp-l" d="M80 34 C84 28 92 26 98 28"/><circle class="sp-r" cx="101" cy="40" r="2.4"/>"""),
"buyer": ("A large company buying a smaller one", SH + """
<path class="sp-f2 sp-o" d="M70 30 L112 22 L134 28 L92 36 Z"/><path class="sp-f3 sp-o" d="M70 30 L92 36 L92 104 L70 98 Z"/><path class="sp-f1 sp-o" d="M92 36 L134 28 L134 96 L92 104 Z"/>
<path class="sp-l" d="M100 48 l8 -1.5 M116 45 l8 -1.5 M100 60 l8 -1.5 M116 57 l8 -1.5 M100 72 l8 -1.5 M116 69 l8 -1.5 M100 84 l8 -1.5 M116 81 l8 -1.5"/>
<path class="sp-f1 sp-o" d="M22 78 L42 74 L52 78 L32 82 Z"/><path class="sp-f3 sp-o" d="M22 78 L32 82 L32 104 L22 100 Z"/><path class="sp-f2 sp-o" d="M32 82 L52 78 L52 100 L32 104 Z"/>
<path class="sp-r-s" d="M40 66 C46 50 56 46 66 48"/><path class="sp-r" d="M62 42 L69 48 L61 53 Z"/>"""),
"chip": ("A brain-recording chip with its pins", SH + """
<path class="sp-f3 sp-o" d="M30 74 L80 98 L130 74 L80 50 Z"/>
<path class="sp-f2 sp-o" d="M30 74 L30 80 L80 104 L80 98 Z"/><path class="sp-f4 sp-o" d="M80 98 L80 104 L130 80 L130 74 Z"/>
<path class="sp-f1 sp-o" d="M52 70 L80 84 L108 70 L80 56 Z"/>
<path class="sp-l" d="M62 70 L80 78 L98 70 M70 66 L80 71 L90 66"/>
<path class="sp-o" d="M38 70 L32 62 M48 65 L42 57 M58 60 L52 52 M102 60 L108 52 M112 65 L118 57 M122 70 L128 62"/>
<path class="sp-r-s" d="M80 50 L80 30"/><circle class="sp-r" cx="80" cy="27" r="3"/><path class="sp-l" d="M70 26 C66 22 66 16 70 12 M90 26 C94 22 94 16 90 12"/>"""),
"people": ("A small team around a shared screen", SH + """
<rect class="sp-d sp-o" x="52" y="20" width="56" height="38" rx="4"/><path class="sp-lc" d="M60 46 L70 38 L80 42 L92 30 L100 34"/><path class="sp-o" d="M80 58 L80 66 M68 68 L92 68"/>
<circle class="sp-f2 sp-o" cx="34" cy="64" r="9"/><path class="sp-f3 sp-o" d="M18 104 C18 84 26 76 34 76 C42 76 50 84 50 104 Z"/>
<circle class="sp-f1 sp-o" cx="80" cy="78" r="8"/><path class="sp-f4 sp-o" d="M66 106 C66 92 72 88 80 88 C88 88 94 92 94 106 Z"/>
<circle class="sp-f2 sp-o" cx="126" cy="64" r="9"/><path class="sp-f3 sp-o" d="M110 104 C110 84 118 76 126 76 C134 76 142 84 142 104 Z"/><circle class="sp-r" cx="102" cy="26" r="2"/>"""),
}


def spot(key: str, size: int = 120, cls: str = "") -> str:
    title, body = SPOTS[key]
    return (f'<svg class="pw-spot {cls}" viewBox="0 0 160 120" width="{size}" height="{int(size * 0.75)}" role="img" aria-label="{escape(title)}">'
            f'<title>{escape(title)}</title>{body}</svg>')


# --------------------------------------------------------------------------------------
# Line icons (viewBox 0 0 24 24, stroke icons that follow currentColor)
# --------------------------------------------------------------------------------------
ICONS = {
    "brain": '<path d="M9 4.5a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 2 5 3 3 0 0 0 3 2V4.5Z"/><path d="M15 4.5a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-2 5 3 3 0 0 1-3 2V4.5Z"/><path d="M9 9h1.5M13.5 13H15M9 15h1"/>',
    "heat": '<path d="M12 3v10.5"/><circle cx="12" cy="17" r="3.5"/><path d="M15.5 6h2M15.5 9h2M15.5 12h1.5"/>',
    "chip": '<rect x="7" y="7" width="10" height="10" rx="1.5"/><rect x="10" y="10" width="4" height="4"/><path d="M10 3v4M14 3v4M10 17v4M14 17v4M3 10h4M3 14h4M17 10h4M17 14h4"/>',
    "hospital": '<path d="M4 20V8l8-4 8 4v12"/><path d="M12 9v5M9.5 11.5h5"/><path d="M10 20v-3h4v3"/>',
    "coin": '<ellipse cx="12" cy="7" rx="7" ry="3"/><path d="M5 7v5c0 1.7 3.1 3 7 3s7-1.3 7-3V7"/><path d="M5 12v5c0 1.7 3.1 3 7 3s7-1.3 7-3v-5"/>',
    "calendar": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/><path d="M8 14h2M14 14h2M8 17h2"/>',
    "shield": '<path d="M12 3 5 6v5c0 4.5 3 8 7 10 4-2 7-5.5 7-10V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>',
    "wave": '<path d="M3 12h3l2-6 3 12 3-9 2 3h5"/>',
    "doc": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4M10 12h5M10 15h5M10 18h3"/>',
    "people": '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.5 2.7-6 6-6s6 2.5 6 6"/><circle cx="17" cy="9" r="2.4"/><path d="M16 14c2.8 0 5 2 5 5"/>',
    "route": '<circle cx="6" cy="18" r="2"/><circle cx="18" cy="6" r="2"/><path d="M8 18h6a3 3 0 0 0 0-6h-4a3 3 0 0 1 0-6h6"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/>',
    "home": '<path d="M4 11 12 4l8 7v9H4z"/><path d="M10 20v-5h4v5"/>',
    "factory": '<path d="M3 20V10l5 3V10l5 3V10l5 3V5h3v15z"/><path d="M7 17h2M12 17h2"/>',
    "scale": '<path d="M12 4v16M7 20h10M5 8h14"/><path d="M5 8 2.5 14a3 3 0 0 0 5 0L5 8ZM19 8l-2.5 6a3 3 0 0 0 5 0L19 8Z"/>',
    "spark": '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M6 18l2.5-2.5M15.5 8.5 18 6"/>',
}


def icon(name: str, size: int = 20, cls: str = "") -> str:
    return (f'<svg class="pw-ico {cls}" viewBox="0 0 24 24" width="{size}" height="{size}" aria-hidden="true" '
            f'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


SPOT_CSS = """
.pw-spot { display: block; overflow: visible; }
.pw-spot .sp-o { stroke: var(--pw-c900); stroke-width: 1.6; stroke-linejoin: round; stroke-linecap: round; }
.pw-spot .sp-f1 { fill: var(--pw-cream); } .pw-spot .sp-f2 { fill: var(--pw-c100); } .pw-spot .sp-f3 { fill: var(--pw-c200); }
.pw-spot .sp-f4 { fill: var(--pw-c300); } .pw-spot .sp-d { fill: var(--pw-c700); }
.pw-spot .sp-sh { fill: var(--pw-c200); opacity: .55; }
.pw-spot .sp-l { fill: none; stroke: var(--pw-c500); stroke-width: 1.3; stroke-linecap: round; }
.pw-spot .sp-lc { fill: none; stroke: var(--pw-cream); stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; }
.pw-spot .sp-hatch { fill: none; stroke: var(--pw-c400); stroke-width: 1; stroke-linecap: round; }
.pw-spot .sp-dash { fill: none; stroke: var(--pw-c500); stroke-width: 1.4; stroke-dasharray: 4 4; stroke-linecap: round; }
.pw-spot .sp-grid { fill: none; stroke: var(--pw-c100); stroke-width: 1; }
.pw-spot .sp-ring { fill: none; stroke: var(--pw-c300); stroke-width: 1.4; stroke-dasharray: 2 5; stroke-linecap: round; }
.pw-spot .sp-glow { fill: var(--peach, #e3b98f); opacity: .28; }
.pw-spot .sp-glass { fill: var(--pw-cream); fill-opacity: .55; }
.pw-spot .sp-thick { stroke-width: 5; }
.pw-spot .sp-w1 { fill: none; stroke: var(--pw-c900); stroke-width: 2; stroke-linejoin: round; }
.pw-spot .sp-w2 { fill: none; stroke: var(--pw-c600); stroke-width: 1.8; stroke-linejoin: round; }
.pw-spot .sp-w3 { fill: none; stroke: var(--pw-c400); stroke-width: 1.6; stroke-linejoin: round; }
.pw-spot .sp-lab { fill: none; stroke: var(--pw-c300); stroke-width: 2; stroke-linecap: round; }
.pw-spot .sp-r { fill: var(--rust, #9a4a22); } .pw-spot .sp-r-s { fill: none; stroke: var(--rust, #9a4a22); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
[data-theme="research-dark"] .pw-spot .sp-r { fill: var(--peach, #e3b98f); }
[data-theme="research-dark"] .pw-spot .sp-r-s { stroke: var(--peach, #e3b98f); }
.pw-ico { display: inline-block; vertical-align: -0.2em; flex: none; }
"""


def contact_sheet() -> str:
    cells = "".join(f'<figure style="margin:0;padding:12px;border:1px solid var(--line);border-radius:8px;background:var(--paper)">{spot(k, 200)}<figcaption style="font:12px var(--font-mono);color:var(--muted)">{k}</figcaption></figure>' for k in SPOTS)
    icons = "".join(f'<span style="display:inline-flex;gap:6px;align-items:center;margin:6px 14px 6px 0;font:12px var(--font-mono);color:var(--ink)">{icon(k, 22)}{k}</span>' for k in ICONS)
    return cells, icons


if __name__ == "__main__":
    import sys
    from pathlib import Path
    out = Path(sys.argv[1])
    cells, icons = contact_sheet()
    out.write_text(f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><link rel="stylesheet" href="sd-kit/bci-sense-board.css"><link rel="stylesheet" href="sd-kit/premium-wow.css"><style>{SPOT_CSS} body{{padding:24px;background:var(--cream)}}</style></head>
<body><div style="display:grid;grid-template-columns:repeat(4,1fr);gap:14px">{cells}</div><div style="margin-top:18px">{icons}</div></body></html>''', encoding="utf-8")

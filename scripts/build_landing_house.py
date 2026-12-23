"""Build docs/index.html (the landing page) from house/index.src.html with the house kit (docs/sd-kit/house-kit, MIT).

    python3 scripts/build_landing_house.py

Markers filled here:
    <!--DEFS-->   the drawkit hatch patterns (once per page)
    <!--FIG-->    the signature drawing (scripts/landing_drawing.py) with its FIG plate and one evidence label
    <!--TOOLS-->  the rows of the tool table, from TOOLS below
Design record: house/LANDING_DESIGN.md. Guards: house/guards (run_all.py) with house/bci-banned-terms.txt and
house/bci-labels.txt."""
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from house_drawkit.scene import defs  # noqa: E402
import landing_drawing as L  # noqa: E402
import explore_drawing as X  # noqa: E402

LABELS = tuple(x.strip() for x in (ROOT / "house" / "bci-labels.txt").read_text().splitlines() if x.strip())

# (group, link, name, what you get). Groups match the filter buttons: learn, labs, dealroom, enterprise.
TOOLS = [
    ("learn", "BCI_ALL_CONCEPTS_STARTUPS_5WHYS.html", "The basics in one list", "Six plain facts, the main laws devices must follow, and all 23 companies and 15 ideas."),
    ("learn", "BCI_FIRST_PRINCIPLES_COURSE.html", "Brain devices from scratch", "An eight-part course with drawings and short quizzes. No background needed."),
    ("learn", "BCI_ATLAS_WHITEPAPER.html", "The full written report", "Every place in the head, every test in people we track and the hospital costs, to read or print."),
    ("learn", "BCI_FIRST_PRINCIPLES_WHITEPAPER.html", "What limits brain devices: a report", "Heat, how clearly a device reads the brain, surgery and money."),
    ("learn", "decks/conference-big-picture-deck.html", "The conference talk", "A slide show for a room, with notes for the speaker."),
    ("learn", "BCI_PLATFORM_SOLUTION.html", "The four-step tour", "What each part of the site is for, in four short steps."),
    ("labs", "BCI_PHYSICS_SAFETY_BENCH.html", "Is it safe? Heat, electric current and body scans (MRI)", "Rough estimates, before anything is built, for whether a device could stay within the body's limits."),
    ("labs", "BCI_ASIC_FLOORPLANNER.html", "Design a brain-recording chip", "Choose a chip's size and get our rough estimate of whether it could stay cool enough in the head."),
    ("labs", "BCI_CAPITAL_HOSPITAL_ROI.html", "Does the hospital make money?", "Example numbers for one surgery: what the hospital is paid and what it spends."),
    ("labs", "BCI_REIMBURSEMENT_PAYER.html", "Will health insurers pay?", "Real treatments health insurers already pay for, with our step-by-step examples of what proof each asks for."),
    ("labs", "BCI_FDA_TRIAL_PLANNER.html", "Steps to US approval (FDA)", "See the US regulator's review steps, the papers it needs and the hospitals that test new devices."),
    ("labs", "BCI_VENTURE_GRADER.html", "Score a company idea", "Score an idea against our own seven questions and download the result."),
    ("labs", "BCI_DECODER_DRIFT_LAB.html", "Does the device still read the brain after a year?", "Our calculation of how reading gets worse as the body heals around a device, and how often doctors might need to adjust it again."),
    ("labs", "BCI_CYBER_PRIVACY_AUDITOR.html", "Hacking and privacy checks", "A checklist for each way a device sends data, and what the regulator asks for."),
    ("labs", "BCI_CLINICAL_OR_LIFECYCLE.html", "Surgery and device removal", "Time an operation and see our estimate of how long a device closed inside the body lasts."),
    ("dealroom", "BCI_INTELLIGENCE_ATLAS.html", "Map of all 23 companies and 15 ideas", "Each one placed by how deep it sits, with charts, tests in people and money over time."),
    ("dealroom", "BCI_HEAD_TO_HEAD.html", "Compare two or three companies", "Put companies side by side and share the link."),
    ("dealroom", "decks/index.html", "Slide shows and company notes", "A slide show and a short written note for each company and idea, plus six overviews."),
    ("dealroom", "BCI_PATENT_SCIENCE_RADAR.html", "Patents: who owns which inventions", "Which inventions are already owned, and where there is still room."),
    ("dealroom", "BCI_KNOWLEDGE_GRAPH.html", "Map of how everything connects", "Click a patient problem and follow it to every company working on it."),
    ("dealroom", "BCI_EXECUTIVE_SCORECARD.html", "Score sheet for our 15 ideas", "We score our own ideas against seven questions. Our scoring, not an outside review."),
    ("dealroom", "BCI_MA_EXIT_MATCHMAKER.html", "Who might want each idea", "Our guess at which large device makers might want each idea. A planning example, not an offer."),
    ("dealroom", "BCI_90DAY_LAUNCH_PLANNER.html", "A new company's first three months", "A plan for the first three months, with the delays most likely to push it back."),
    ("enterprise", "BCI_COMMUNITY_HUB.html", "Team workspaces", "Save your results, share them by link and see what your team changed."),
    ("enterprise", "BCI_PRICING_PILOT.html", "Prices and free trial", "Prices, a free trial of this site, and how much money we are asking investors for."),
    ("enterprise", "BCI_DEVELOPER_MCP_CONSOLE.html", "Use our data in your own programs", "For programmers: connect your own software to our data, and check nobody changed it."),
]
GROUP = {"learn": "Learn", "labs": "Try it", "dealroom": "Companies and money", "enterprise": "For teams"}


def tool_rows():
    out = []
    for g, href, name, what in TOOLS:
        out.append(f'<tr class="hub-card" data-pillar="{g}"><td><a href="{href}">{escape(name)}</a></td>'
                   f'<td>{escape(what)}</td><td><span class="hk-pill">{GROUP[g]}</span></td></tr>')
    return "\n              ".join(out)


def _page_info(path):
    import re, html
    t = path.read_text(encoding="utf-8")
    title = html.unescape(re.search(r"<title>(.*?)</title>", t, re.S).group(1))
    desc = html.unescape(re.search(r'<meta name="description" content="(.*?)"', t, re.S).group(1))
    name = title.split(" · ")[0].split(":")[0].strip()
    parts = re.split(r"(?<=[.!?])\s", desc.strip())
    first = parts[0]
    if len(first) < 70 and len(parts) > 1:
        first = parts[1]
    if ": " in first and len(first.split()) > 20:
        first = first.split(": ", 1)[1]
        first = first[0].upper() + first[1:]
    words = first.split()
    if len(words) > 24:
        cut = " ".join(words[:24])
        for sep in ("; ", ", "):
            i = cut.rfind(sep)
            if i > 40:
                cut = cut[:i]
                break
        first = cut.rstrip(",;:") + "."
    return name, first


def startup_rows():
    rows = []
    for kind, folder in (("Device idea", "startups"), ("Software idea", "products")):
        for f in sorted((ROOT / "docs" / folder).glob("*.html")):
            if f.name == "index.html":
                continue
            name, what = _page_info(f)
            rows.append(f'<tr><td><a href="{folder}/{f.name}">{escape(name)}</a></td>'
                        f'<td>{escape(what)}</td><td><span class="hk-pill">{kind}</span></td></tr>')
    return rows


def fill(name, fig):
    src = (ROOT / "house" / name).read_text(encoding="utf-8")
    counts = {g: sum(1 for t in TOOLS if t[0] == g) for g in GROUP}
    src = src.replace("<!--DEFS-->", defs()).replace("<!--FIG-->", fig).replace("<!--TOOLS-->", tool_rows())
    for g, n in counts.items():
        src = src.replace("{{N:" + g + "}}", str(n))
    src = src.replace("{{N:all}}", str(len(TOOLS)))
    rows = startup_rows()
    src = src.replace("<!--STARTUPS-->", "\n              ".join(rows)).replace("{{N:startups}}", str(len(rows)))
    for left in ("<!--DEFS-->", "<!--FIG-->", "<!--TOOLS-->", "<!--STARTUPS-->", "{{N:"):
        assert left not in src, f"unfilled marker {left} in {name}"
    return src, counts


def build():
    """Home is the guide only; the role picker, tool table, search and heat check live on explore.html."""
    fig = L.depths().figure(L.TITLE, "Teaching picture", 1, L.CAPTION, labels_ok=LABELS)
    home, counts = fill("index.src.html", fig)
    explore, _ = fill("explore.src.html", X.heat().figure(X.TITLE, "Teaching picture", 1, X.CAPTION, labels_ok=LABELS))
    (ROOT / "docs" / "index.html").write_text(home, encoding="utf-8")
    (ROOT / "docs" / "explore.html").write_text(explore, encoding="utf-8")
    return {"status": "PASS", "pages": ["index.html", "explore.html"], "tools": len(TOOLS), "groups": counts}


if __name__ == "__main__":
    print(build())

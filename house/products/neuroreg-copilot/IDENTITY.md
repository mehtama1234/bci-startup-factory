# NeuroReg Copilot: identity brief

NeuroReg Copilot is a software prototype by NeuroForge OS. It has not been tested with real users or device teams, and
no regulator has approved it. It gives no regulatory advice. This brief sets how the product looks and sounds inside the
shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never overrides that style.

## The one idea only this product has

The held line. A connected implant's software is built from dozens of libraries written by others. NeuroReg Copilot
reads the software parts list (an SBOM, software bill of materials) one line at a time. A line is "held" when its
library and version match the built-in list of six flaw IDs, or when the file itself lists an unfixed serious flaw.
A held line means a person must look before filing. It never means the device is unsafe, and a clear line never
means it is safe.

The honest twist is part of the identity: the built-in list is short, one of its six IDs points at the wrong product,
and two of the four checks cannot hold today. The product says so on every surface.

## Real user

A regulatory or quality engineer at a small implant company, getting ready for a filing with the US regulator, the FDA
(Food and Drug Administration). They have a parts list exported from the firmware build. They want a quick first pass
before the security expert looks, and a record they can quote. They are sceptical by trade and read every footnote.

## Voice: sober, exact, traceable

- **Sober.** No alarm and no comfort. A match is "held for a person", never "danger". A clear line is "no match in
  the six-ID list", never "safe".
- **Exact.** Name the library, the version, the flaw ID and the check by number. Count lines, not vibes.
- **Traceable.** Every claim says where it comes from: the file, the six-ID list, the code, or a public record.
  Sentences of 25 words or fewer. Headings say what the section shows.

Words we use: parts list, line, library, version, held, clear, six-ID list, first pass, placeholder, not run, not
checked, the team says.

## One set of words on both surfaces

The landing page and the product screen use the same words for the same things:

- **six-ID list** for the built-in list of six flaw IDs (never "example flaw list" or "six-flaw list");
- **material safety** for the ISO 10993 item in the report (never "body-safety");
- **implant** for the device (never "brain implant" on one surface and "connected device" on the other);
- **a quick first pass before your security expert looks** for what the product is for (never "practise").
- **A first look at an implant's software parts list, one line at a time** as the one opening line on both surfaces
  (the landing page's heading and the screen's heading; never "line by line" on one and "one line at a time" on the other).
- **the version this check stops holding it from (not checked; not a fix)** for the version a held row names (never
  "the version that clears it", which reads like a fix).
- **Example: no match in the six-ID list** for the built-in parts list whose three libraries are all newer than the listed versions (never "up-to-date firmware", because those versions were not checked).

The opening states the job, not a verdict: the FDA asks for a full software parts list and a plan for known flaws.

## The verified fact about the six IDs

Both surfaces state the same fact. The six IDs were looked up in the US National Vulnerability Database (NVD). Five
match their named library. CVE-2023-5152 points at D-Link products, not Zephyr, so a Zephyr hold cites the wrong ID.
The versions and risk levels attached to the six IDs were not checked. The screen says this in its "What this prototype
can and cannot tell you" box, in the result hint above the matches table, and on any held ledger row that cites it.

## Suggested versions are not advice

The server's six-ID list carries a suggested update version for each ID (for example "mbedTLS 3.6.0 or newer"). The
check itself clears a line from an earlier version (mbedTLS 3.0.0). The screen never shows the suggestion as an
instruction. The matches table's column is "Versions (not checked)": it gives the list's suggestion marked "Not
checked", then the version the check clears from, then the wrong-product note for the Zephyr ID. A held ledger row
names the version the check stops holding it from, marked "not checked; not a fix". The PDF summary is built by the
server and still carries the server's suggestion text as plain advice, and its Zephyr line still cites the wrong ID.
That is a known gap until the server's wording changes, so both surfaces say it next to the PDF download: the screen
under "Download PDF summary" and in "What else is in these files", the landing page in its download step.

## The limit line

The screen ends on the product's own plain limit line: it claims no more than the prototype can show, and a clear line
is not a regulator's verdict. The words "Truth-in-Evidence Charter" stay on it, in brackets, because the fleet server
checks for them.
Words we avoid: safe, secure (as a verdict), compliant, approved, cleared, guaranteed, any claim of results, users or
customers.

## Mark: the held line

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a short column of four hand-ruled lines, the parts list;
- the third line is pulled out to the right of the others and caught by a square bracket: the held line;
- the last line is dashed: the check that is not run.

The wordmark sits beside it in the same SVG: "NeuroReg" in the house display serif and "COPILOT" in the house mono.
The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** A first look at an implant's software parts list, one line at a time. FIG. 1: the held line. Status and next step.
2. **Counts.** Six flaw IDs (five match their named library in the NVD; versions and ratings not checked), four
   checks (one real check; one is a placeholder; one is always done; one passes if any library is listed), two file
   layouts, not tested with real users.
3. **An implant runs on libraries other people wrote.** The device team's worry, in our words, and the law that asks
   for the parts list (Public record).
4. **Each line of the parts list is held or left clear.** The three steps, from file to report.
5. **Only one of the four checks can catch a flaw today.** The four checks by name, gaps drawn as gaps, and the fifth
   item that is not about your device.
6. **The six-ID list is short, and one ID names the wrong product.** What is known, with the NVD links, and what is not.
7. **Change a version, then check the line again.** The product screen's parts ledger, from the code; not run here,
   and what it cannot prove. FIG. 2 draws one ledger row in its three moments.
8. **What runs in the code, and what is not built.** In and out, example prices marked not live.
9. **Side column.** Where it stands, three labels on this page's claims, three open questions for the team.

## Signature drawing

FIG. 1, from `scripts/products/neuroreg-copilot_drawing.py`: a drafting slab holding a card tray. Each standing card is
one library from the parts list. One card is lifted out of the tray: the held line, the one rust part. A dashed path
runs from it to a small stack of six thin cards, the built-in flaw list. Beyond them sits the report. A ghost box
stands for the patch plan check, which is a placeholder. Label: Teaching picture.

FIG. 2, from the same script (argument `ledger`): one ledger row drawn three times, in ink only, because the page's
one rust part is in FIG. 1. The row has the library name, a version box and a state pill. First the pill is solid and
hatched: "Held · CVE-2023-45199". Then a new version is typed and the pill is a dashed ghost: "Edited, not checked
yet". Last it reads "Was held; now clear, in the short list only", the screen's "Was held (...). Now clear in the
short list only." cut short so the labels fit a phone. Label: Teaching picture.

## Signature interaction

"The parts ledger." After a check, the product screen lists every library from the file as a ledger row, with its
version in an editable box and a pill: held (with the flaw ID) or clear. The engineer types a newer version for a held
line, and the row is marked "edited, not checked yet". "Check again with these versions" sends the edited parts list
through the existing `/api/audit/upload-sbom` call. A before-and-after strip then counts held lines before and after,
and each row says whether it changed. The screen says plainly that clearing a line only means the short list no longer
matches. Flaws the user's own file lists are counted in the counts row, not shown as held rows; a note above the
ledger says so, so 0 held lines beside 1 serious flaw does not read as a contradiction. Ink only; the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.

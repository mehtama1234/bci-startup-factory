# VenoLink Stent-16: identity brief

VenoLink Stent-16 is a made-up working name (the "16" is a placeholder, not a confirmed contact count) for one of our untested ideas, by NeuroForge OS. It is a plan on paper.
Nothing is built, nothing has been tested in animals or people, and the US regulator (FDA) has not allowed it for sale.
This brief sets how the idea looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never
overrides that style.

## The one idea only this startup has

No skull opening is planned for the stent, because the implant travels inside a vein. (A separate small operation for
the electronics may be needed; not decided.) That buys one hard rule in return: the vein must
stay open. Everything on the page follows from that trade. The stent-electrode rests against the wall of a large vein on
top of the brain, and before it opens, the catheter lab doctor checks how much of the vein it would fill against one
line: 25% or less (our model's target, not measured).

## Real user

First, a person with severe paralysis, for example from ALS (a disease that slowly stops nerves from moving muscles),
and the family carer beside them, often tired and worried. Second, the catheter lab doctor: gloved, eyes on live X-ray,
in a dim room. Third, the care team and the hospital that would run a test.

## Voice: careful, plain, kind

- **Careful.** Every number says where it came from. Every gap is named as a gap. Nothing is promised.
- **Plain.** Short sentences, everyday words, each medical word explained once. Say what the screen says, word for word.
- **Kind.** Written for a carer at the kitchen table as much as for a doctor. No alarm in the words, no blame
  ("You did nothing wrong").

Words we use: vein, stent, the 25% line, clicks, backup board, carer, not known yet, not tested.
Words we avoid: breakthrough, mind reading, seamless, any claim of results, any claim of FDA clearance or approval.

## Mark: the open vein

A small hand-drawn mark, drawn as inline SVG in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- two gently wavering lines: the walls of a vein, seen from the side;
- a short criss-cross mesh between them: the stent pressed against the walls;
- three small dots where the mesh crosses: the metal contacts that pick up brain signals;
- a dotted line running through the middle and out both ends: blood still flowing past.

The wordmark sits beside it in the same SVG: "VenoLink" in the house serif and "Stent-16" in the house mono, set with
kit tokens only. The kicker beside it says once: "Working name: the 16 is a placeholder", so the brand never
undercuts itself later. The same SVG is used in the page's opening and at the top of the catheter lab screen (the vein-fill
check).

## Story: the order of the argument

1. **Opening.** A brain implant that would travel up a neck vein, so the skull stays closed. Under the mark and
   headline, nothing stacks up: one compact status block (stage, tests, FDA, contact address, our stake), three short
   labelled lines (Who we want, What we would ask of you, Next step), then one call to action.
2. **The problem.** Clear thoughts, but no way to press a call button; today's implants need the skull opened.
3. **The route (signature drawing).** Neck vein, brain vein, home computer. One rust part: the stent-electrode.
4. **The trade.** No skull opening, but the vein must stay open: the 25% line (Our calculation) and the 180-day
   blood-thinner period (an assumption, not a calculation, and labelled apart from the 25% line).
5. **The catheter lab screen (signature interaction).** Try the vein-fill check before the stent opens.
6. **What others have shown on this route.** Four public sources (a trial record, one company talk, two journal
   papers), none about our design, then our open gaps.
7. **Home screens.** Clicks by trying to move, and a backup board that never needs the implant. Draft designs. One
   moment is shown open: Call carer, as a designed screen sequence, one screen per line (ring, calling, no answer,
   second contact, Stop calling), never a paragraph. Everything else waits in one fold, in order, first use before
   daily use.
8. **Choices not made.** Where the electronics sit, how many contacts, whole implant or checks only.
9. **The first version stays on the bench.** What is in, what waits.
10. **Six steps to an FDA decision, none started.** The one example price sits in the same fold as the cost, time
    and payment examples, so a buyer finds money in one place.
11. **Side column.** The three labels, six ways the vein route could fail, eighteen months of plans.

## Signature drawing

FIG. 1, from the drawkit script `scripts/startups/venolink-stent_drawing.py`: a block of brain with the large vein on
top, the stent-electrode inside it, the dotted catheter route up from the neck vein, a ghost box for the unchosen
electronics, and the home computer. Its caption says "No skull opening is planned for the stent", never "the skull
stays closed" as a fact. The one rust part is the stent-electrode. Label: Teaching picture.

## Signature interaction

"Check the vein before the stent opens." A drawn cross-section of the vein with the stent lining its wall, the 25% line
drawn as a dashed ring (the only dashed shape), a fill gauge beside it, and above the gauge a small drawn clock for
X-ray time so far. Under the drawing, a two-cell readout shows both big numbers: predicted vein fill, and X-ray time
so far marked "limit not set" (drawn as a gap). The doctor picks a made-up predicted vein fill (14%, 25%, 31%) or
"Check lost". The drawing, the gauge and the exact words of the Position check screen change with it. The screen
shows two big numbers everywhere we describe it: predicted vein fill against the 25% line, and X-ray time so far. At 25%
the words say "on the line" and call 25% our model's target, not a measured safe limit. Over the line,
the Accept button stays locked until the doctor marks that a reason is typed. Pressing Accept shows the confirm words.
All words come from the catheter lab screen designs already on the page. Ink only, no rust. Label: Teaching picture.
No measured data.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark on the page, and it belongs to FIG. 1.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Source headings name one finding each, or say plainly when a study reported two separate outcomes.
- Partner asks say what we would ask the partner to do or give, not only our own next task.
- Meta description and captions never state that the skull stays closed as a fact about an unbuilt device.

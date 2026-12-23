# NeuroReimburse: identity brief

NeuroReimburse is a software prototype by NeuroForge OS. It runs on our own test server. It has not been tested with
real users, billing teams, coders or insurers, and no regulator has approved it. It is not medical coding advice. This
brief sets how the product looks and sounds inside the shared house style (`house/HOUSE_STYLE_BRIEF.md`). It never
overrides that style.

## The one idea only this product has

Claim by claim, money billed against money paid. A billing team pastes a batch of made-up claims for a brain-device
operation. The prototype counts the denied claims against a fixed 25% line, and sets the device price against the
hospital's standard payment plus an add-on. The answer is "ready" or "hold". A denied claim on one of these operations is
a large unpaid bill, so each denial is worth seeing on its own, not only as a percent.

## Real user

A hospital billing lead or a device market access manager. Market access teams get insurers to pay for a new device.
They have a spreadsheet of claims and an afternoon. They want the denial share, the money paid and the device-price gap,
in a form they can hand to a coder or a finance lead. They do not want praise, alarm or sales talk.

## Voice: exact, plain, level

- **Exact.** Dollars, counts and percent every time. Name the limit, the number in the file and the distance between.
- **Plain.** Billing words are explained once: claim, denial, payer, CPT code, DRG, NTAP. One idea a sentence, 25 words
  or fewer. Headings say what the section shows.
- **Level.** A denial is "denied", not "a disaster". A hold is "hold", not "fail". No alarm words, no promises.

Words we use: claim, denied, paid, billed, payer, the 25% line, hold, ready, device-price gap, made-up example, fixed
rule, not checked, not tested, a gap.
Words we avoid: maximize, optimize, revenue recovery, guaranteed, compliant, approved, any claim of users, customers,
sales or measured results. Never say the hospital "keeps" money or that the device price "eats" the payment: the money
check is not a margin.

## Statements that must read the same on the page and the screen

- **Money check.** "Whether the standard payment plus add-on beats the device price by at least $5,000 (an example
  threshold). Other costs of the stay are left out." No guess about what hospitals will do.
- **Short name for the money check.** Call it "the $5,000 money check" in headings, the counts strip and owner
  choices. Never coin a phrase such as "payment-over-device-price floor".
- **The three answers.** The page's step 3 names all three: "ready", "hold" (also when insurers paid nothing), and
  "Check statuses" when some claims have no status.
- **Example device name.** The screen's report title starts as "Example deep brain stimulation lead (made-up)". Never
  name a real product, or a device that is not a brain device.
- **Rule figures.** Figures in the counts strip, such as "$28,000", stay on one line.
- **Four-market trial check.** "Runs on fixed made-up numbers, so it always passes on an upload. It does not change the
  answer." Never "not built", never "included" without the rest.
- **What the server keeps.** It does not keep the uploaded file or the claim rows. It keeps the file name, the report
  title, and the totals and counts per code and payer, with no time limit, until someone signed in to the team's account
  deletes them. There is no delete button yet; a team can only delete all its data at once, through the API. On the
  landing page this sits once, under the counts. On the screen it sits at step 2, where the claims are sent.
- **Opening.** The landing page's opening carries only "Do not upload real patient data" and the HIPAA line.
- **Patient data.** One message everywhere: made-up claims only, because the test server is not set up for HIPAA. The
  screen's step 1 notice says "Use made-up claims only. The test server is not set up for HIPAA." Never give steps for
  cleaning real claims, which would read as a how-to for sending them.
- **What the problem asks.** The team wants to see the device price set against the hospital's standard payment. Never
  promise a profit-or-loss answer.
- **Plain pointers.** Name where a setting lives in words a non-technical reader can follow: "a made-up device price and
  hospital payment, which you can change under Advanced in step 1", not "the numbers under Advanced".
- **The ask.** "Ask to try it on a test batch (no real patient data)". It goes to the shared pilot page; no contact route
  of our own exists yet.

## Mark: the claim slip

A small hand-drawn mark in one ink colour (`currentColor`), no rust, no fill colour, no gradient:

- a claim slip with a folded top corner: one sheet from the claims list;
- four ruled rows on it, each with a small tick at the left, except the third row, which has a small cross and a
  line struck through it: one denied claim in a batch.

The wordmark sits beside it in the same SVG: "NeuroReimburse" in the house display serif and "CLAIMS CHECK" in the house
mono. The same SVG is used in the landing page's opening and in the product screen's app bar.

## Story: the order of the argument

1. **Opening.** A check of insurance claims for brain-device surgery. Status, the test server and the patient-data warning.
2. **One denied claim leaves a large bill unpaid.** The billing team's afternoon, in our words: not an interview.
3. **Six claims, one denial, one device price.** FIG. 1 and the three steps: paste, check, read and download.
4. **Counts.** The three fixed rules behind every answer, and "tested with real users: not yet".
5. **Plain sums, rough formulas and stand-ins.** What the arithmetic does, where it guesses, and the add-on in detail.
6. **Three questions only a coder or an insurer can answer.** The open gaps, drawn as gaps.
7. **What the test server does today, and what it leaves out.** In and out, and the example prices marked not live.
8. **Side column.** Where it stands (no regulator, no sales, no patient data), the three labels, four owner choices.

## Signature drawing

FIG. 1, from `scripts/products/neuroreimburse-pro_drawing.py`: a drafting slab holding six claim columns from the
made-up example. Each column's height is the money billed. One claim was denied and paid nothing, so it lies flat: it is
the one rust part. Behind the claims stand two blocks for the hospital money check: the device price and the standard
payment plus add-on. A ghost box stands for review by a certified coder and real insurer contracts, which are not built.
Label: Teaching picture.

FIG. 2, from the same script (`still` argument): a flat ink still of the screen's denial line, so the page and the
screen read as one product. A ruler from 0 to 100% with a solid mark at 25%, a dashed mark at 35% and a hatch past the
25% line; a pointer at 25% (1 of 4 claims denied); four claim bars below, the denied one hatched. Ink and hatch only,
because the page's one rust mark is the denied claim in FIG. 1. It is drawn at its own 300px width so no label falls
under 14px. Label: Teaching picture.

## Signature interaction

"The denial line." On the product screen, a ledger draws every claim in the box as a row: a bar for money billed, filled
for money paid. Denied claims are hatched. Above it, a ruler shows the denial share against the 25% line, and the 35%
line used for the second flag. The ledger redraws as the user types or loads an example. The user can tap any denied
claim to preview "if this appeal is won". The ruler and the counts move at once, and say in words how far the batch sits
from the line. Each ledger row is named the way a billing lead counts: by its claim_id ("CLM-101"), or "Claim 1" to
"Claim 6" when there is none. The CSV line number appears only in an input error, as "(line 2 of the box)". Every share
on the screen is rounded the same way, to whole percents and whole points: the counts row says "1 (17%)" and the ruler
text says "17%. That is 8 points under the 25% line." The counts row's third cell is "Answer from the last check". It matches the verdict in step 3: when
claims have no status, a pass shows "Check statuses" in the hold style, not "Ready". The ledger is marked as a preview: it never changes the box, and the answer and saved record come only
from the existing `/api/reimburse/upload-claims` call. If the box changes after a check, the result says so. Ink only;
the screen's one rust mark is the "you are here" step.

## Rules carried from the house

- Coffee, cream and ink only. At most one rust mark per page or screen.
- Evidence labels only: Public record, Our calculation, Teaching picture.
- No contact route yet. No email, form, phone number or booking link.
- Example prices are marked "example price, not live".
- Never claim FDA clearance or approval, revenue, customers, users or measured results. Keep every "not tested" line.

# RetinaPulse Clinical: end-to-end plan

This is our untested idea. RetinaPulse Clinical is a working name we made up. Nothing has been built or tested in animals or people.
We have no customers, sales, partners or approval from any regulator.

Every figure carries one evidence label:

- **Public record**: from a public source, such as a published study or the public list of tests in people.
- **Our calculation**: our own score or rough estimate, never measured.
- **Teaching picture**: drawings that explain how the idea would work.
- Example money numbers for planning, not real sales, carry **Our calculation**.
- On the page, each example money figure sits under one **Our calculation** label. Our rough guesses and rough counts carry no label of their own on each line. One shared **Our calculation** note under the evidence list says they are rough estimates, not worked out in detail.

Sources used: the `retinapulse-clinical` entries in `docs/atlas_data/*.json`, `docs/memos/retinapulse-clinical.html` and
`docs/decks/retinapulse-clinical.html`. Anything else is marked "not known yet".

Identity (mark, voice and page order) is in `IDENTITY.md` in this folder. The landing page is
`docs/startups/retinapulse-clinical.html`. It has a working model of the square button: a short press switches
setting, and a hold steps the brightness by the four-state rule in section 4. During the first second of a hold, a line
closes round the inside of the square, so a hold looks different from a press. It shows five steps for the picture only;
the real number of steps is not known yet.

## 1. What it is, in one line

A tiny chip placed under the retina, powered by invisible light from camera glasses, to bring back some central vision.
A similar chip helped some people with dry AMD read more letters. No result we cite is for retinitis pigmentosa,
and nothing of ours has been tested in any animal or person.
The kit is years away: our example is 54 months before any sale. Our safety software may come first; that choice is still open.

## 2. Who it is for, and the problem

**The problem.** Age-related macular degeneration (AMD) is an eye disease of older age. Retinitis pigmentosa is an inherited eye disease.
Both kill the eye's light-sensing cells. No drug can grow those cells back.
Advanced AMD takes central vision, the sharp middle part used for reading and faces, and leaves the edges.
Retinitis pigmentosa usually narrows sight from the edges first, like a tunnel. It can later take the middle too.

**The hard part.** The retina is paper-thin and easily harmed by heat. Light from the glasses must stay under eye safety limits.
Each electrical pulse must also be balanced, so no charge builds up in the tissue.

| Who | What they need |
|---|---|
| Patients | People with advanced AMD or retinitis pigmentosa who can no longer read letters. They want to read and move around more easily. The first glasses, if ever built, would be only for reading while sitting down. They would not be for walking around. |
| Clinicians | Retina surgeons who place the chip. Low-vision therapists who tune the glasses and train patients. |
| Buyers | University eye surgery centres and low-vision clinics. They need the hospital payment to cover the kit and the training. |
| Test monitors | People who run and check tests in people. They need signed, locked electronic records. |

## 3. The product

All parts are planned. None is built.

| Part | What it does |
|---|---|
| Camera glasses | A small camera films the scene. The glasses beam the picture as near-infrared light, just beyond what eyes can see. |
| Chip under the retina | Works like a tiny solar panel. It turns the light into small electrical pulses. It has no wires or battery inside the eye. |
| Safety checks | Software inside the glasses and clinic tools. It would keep light power and heat under safety limits, and keep pulses balanced (planned, not built). |
| Clinic tuning software | Lets a therapist adjust brightness and contrast for each patient, and track reading scores. |
| Test records software | Keeps signed, locked records of every visit in a test in people. It aims to meet the US rules for electronic records, called Part 11. |

**How it is used.** A surgeon places the chip under the retina in an outpatient eye operation. Later the patient wears the glasses daily.
A therapist tunes the settings over several visits. Surgery length and number of visits for our chip are not known yet.

## 4. Product UX

This whole section is our design proposal. Nothing here is built or tested with users.
Every time and number below is our planning guess, not measured.

**Rules every screen follows.**
- Patients have very low vision. So every patient step speaks aloud, and also buzzes the glasses frame for people who hear poorly.
- The glasses have three physical buttons with different shapes, so a patient can tell them apart by touch.
- Every clinic screen has one main action, works with a screen reader, and never shows meaning by colour alone.
- The patient never has to judge safety. The safety check does that, and it always wins over any setting.
- If anything stops, the glasses go quiet. Our design goal is that the patient keeps the side vision they use today.
- The glasses are for reading while sitting down. They are not for walking around.
- Patient words stay plain. The voice says "reading setting", never "mode". Rules and record words stay out of the patient's journey.

### The people, and how the work passes between them

| Order | Who | What they hand on |
|---|---|---|
| 1 | Patient, with a carer if they like | A request for an eye exam |
| 2 | Retina surgeon | A signed surgery record and a "ready to tune" flag |
| 3 | Low-vision therapist | A locked set of glasses settings and a training plan |
| 4 | Patient at home | Daily use logs, kept on the glasses until the next visit |
| 5 | Test monitor | Signed and locked visit records for the regulator |
| 6 | Hospital buyer | A yes or no on buying the kit, based on cost and payment |

Each handover is one screen with one button, such as "Send to therapist". The person receiving it sees who sent it and when.

### Patient (and carer)

**First use, at the clinic, with the therapist in the room.**

1. **Put on the glasses.** A chime plays. The therapist guides the patient's finger to the round button.
   A voice says "Hello. I am your glasses. This is the round button. Press it to start."
2. **Press the round button.** A voice says "Checking the chip." It takes a few seconds. The exact time is not known yet.
3. **Chip found.** A voice says "Your chip is getting light. Your therapist will now set it up with you."
4. **Practice the three buttons.** The voice names each one as it is pressed: "Round: start or stop." "Square: reading setting." "Ridged: help."
5. **Learn the one safety rule.** A voice says "Use me sitting down to read. Take me off before you walk around."
6. **Go home.** The therapist sends the settings. A voice says "Your settings are saved. You are ready to use me at home."
7. **Take home the printed sheet.** Large print, high contrast. It lists the three buttons, the clinic number and the eye emergency words below.

If the chip is not found at step 2, see "Chip not found" in the table below.

**Daily use, at home.** Always sitting down.

1. **Morning.** Take the glasses off the charger and put them on. A voice reads the battery, such as "Battery full."
2. **Press the round button to start.** A voice says "Starting. Reading setting." One short buzz.
3. **Read.** Look at the page. Press the square button to switch setting. A voice says "Large print setting" or "Reading setting".
4. **Brighter or dimmer.** Hold the square button down. A press shorter than 1 second switches setting. A hold of 1 second or more changes brightness.
   In plain words for the patient: "Hold square. It gets brighter each second. Let go when it looks right. If it is already as bright as it goes, holding makes it dimmer."
   The brightness rule, in four states (the page uses the same rule, and its "Hold the square button" model follows it):
   1. Start of hold: one step brighter each second, saying "Brighter" with a buzz. If already at the top, one step dimmer, saying "Dimmer".
   2. Reaching the top: it says "This is the brightest your therapist set". If still held, it steps dimmer.
   3. Reaching the bottom: it says "This is the dimmest your therapist set". If still held, it steps brighter.
   4. Letting go: the level stays where it is.
   How many steps the range has is not known yet. The therapist sets the top and bottom.
   The 1-second hold and 1-second step are our planning guesses, not measured.
5. **Stop when you choose.** Press the round button. A voice says "Stopped. Press round to start again." One short buzz.
6. **Help.** Press the ridged button. A voice reads the last message again, then the clinic number, then the eye emergency words.
7. **Night.** Put the glasses in the charger cradle. It is shaped so they only sit one way. A voice says "Charging. See you tomorrow."

A stop the patient chose gives one short buzz and no reason. A fault stop gives two long buzzes and always says the reason first.
Rule for every day: "Use me sitting down to read. Take me off before you walk around."

**Eye emergency words.** The help button and the printed sheet both say:
"If your eye hurts, looks red, you see flashes, or your sight suddenly gets worse, take the glasses off. Call [number your clinic sets] now, day or night. If no one answers, call your local emergency number."
The clinic sets that number at the first visit. The voice reads out the real number, not the words in brackets. Our proposal is that it reaches the hospital's on-call eye doctor at night.
Whether each clinic can staff a night line is not known yet. The last line, "call your local emergency number", is our proposal; no clinic has agreed it yet. The glasses never judge an eye emergency themselves.

**The carer's part.** The carer cannot change settings.

1. **Pair the earpiece.** The therapist pairs it at the first tuning visit, with the carer there. A voice says "Earpiece paired. You will hear what I say."
2. **Daily help.** The carer may put the glasses on the patient, press round to start, and seat them in the charger at night.
3. **When the carer hears "Please call your clinic".** Two messages end this way: "Something is not working", and a signal loss that keeps happening.
   Take the glasses off and put them on the charger. Press ridged to hear the clinic number, then call it. For eye pain or sudden sight change, use the emergency eye number instead.

**Between visits: the patient phones the clinic.**

1. The patient or carer calls the clinic number read by the help button.
2. The therapist asks what the glasses said. Settings cannot change over the phone, since tuning happens only in the room.
3. The therapist books a visit or sends spare glasses. Our planning goal is within 2 working days.
4. At the visit, the therapist screen shows the last error as soon as the glasses connect.

While waiting, the patient uses their own sight as they do today. Stopping the glasses is designed to leave today's sight as it is.
The operation itself, though, carries a risk to the sight the patient still has.

**What the patient hears when something goes wrong, and the safe fallback.**

| Problem | Exact words spoken | What happens next |
|---|---|---|
| Chip not found (first use) | "I cannot find your chip yet. Please keep still. Your therapist will help." | The therapist screen says "Chip not found. Check the glasses sit straight, then press Try again." After 3 tries the screen says "Still no chip signal. Note it in the record and tell the surgeon." The patient then hears "Your chip is not answering today. This is not an emergency. Your clinic will book a check with your surgeon." The therapist presses "Book surgeon review". The patient goes home without using the glasses. |
| Glasses cannot reach the chip | "Signal lost. Look straight ahead. I am trying again. If you cannot look straight ahead, press round to stop." | Retries for about 10 seconds, then says "Stopped. Press round to try again. If this keeps happening, please call your clinic." |
| Battery low | "Battery low. About 15 minutes left. Put me on the charger soon." | At empty: "Battery empty. Stopping now. Stopping the glasses does not stop your own sight working." The glasses stop sending light. |
| Light too strong for safety | "I turned the light down to keep your eye safe." | Power drops at once. The event is logged for the therapist. |
| Glasses too warm | "I am too warm. Stopping for a few minutes." | Light stops for about 5 minutes. If the patient presses round before then, they hear "Still cooling down. About 3 minutes left." The real minutes left are spoken. The light stays off. After cooling: "I have cooled down. Press round to start." |
| Something unknown | "Something is not working. Stopping now. Stopping the glasses does not stop your own sight working. Please call your clinic." | Light stops. The clinic sees the error when the glasses next connect at the clinic. |

The 15-minute, 10-second and 5-minute values are our planning guesses, not measured. In every case our design is that the glasses fail quiet: no light, so no stimulation. Nothing is built, so this is a plan.
The spoken words about your own sight state a design goal, not a promise. The surgery itself can harm the sight the patient still has.
The page says this caveat openly, next to the design goal, not only inside a fold.

### Retina surgeon (and theatre nurse)

1. **Patient fit screen.** Shows eye scans, the checklist and any reasons to stop. Action: mark "suitable" or "not suitable".
   - If "suitable": the patient moves to the surgery list, and the next screen is the surgery day check.
   - If "not suitable": the surgeon picks a reason from a short list. The record shows "Not suitable", the reason, the date and the surgeon's name.
     The surgeon tells the patient in person. The referring eye doctor gets a letter with the reason. No chip is booked.
     The next screen is the patient list. The record can be reopened if the patient's eyes change.
2. **Surgery day check.** The nurse scans the chip box and the patient wristband. Action: "Confirm match".
3. **After surgery.** A short form for where the chip sits and any problems. Action: "Sign and send to therapist".

**When something goes wrong.** If chip and record do not match, the screen says "Stop. This chip does not match this patient."
It names the mismatch, such as a wrong batch or an expired date. Surgery cannot be marked as started until it is fixed.

### Low-vision therapist

1. **Inbox.** Shows patients flagged "ready to tune" by the surgeon. Action: open the patient.
2. **First tuning visit.** Shows brightness, contrast and a live view of what the camera sends. Action: "Save settings".
3. **Set the home range.** Shows how far the patient may move brightness at home. Action: "Lock range".
4. **Training plan.** Reading exercises for the next weeks. Action: "Assign plan". The glasses read it aloud at home.
5. **Progress visit.** Shows letter-reading scores, the home use log and the last error. Action: "Book next visit".

**When something goes wrong.**
- Setting too strong: "This is above the safe light limit. The highest safe value is shown." The save button stays off.
- Glasses not connected: "Glasses not connected. Showing the last saved settings." A "Reconnect" button is the only action.
- Reconnect fails 3 times: "Still not connected after 3 tries. Use the spare glasses, or book a repair." Main action: "Use spare glasses". A smaller link: "Book a repair".

### Test monitor and hospital buyer

**Test monitor.** A test monitor is the person who checks the records of a test in people.

1. **Sign in.** Hospital account plus a one-time code. The first screen opens the oldest unsigned visit.
2. **Test records.** Every visit, side effect and signed change. Action: "Sign and lock".
3. **Audit view.** Who changed what, and when. Action: "Export report".
4. **Hand on to the regulator.** The screen says "Report locked. Ready for your sponsor to send." The sponsor's own staff send it; our software does not.

**Hospital buyer.**

1. **Sign in.** Hospital account. The first screen opens the kit and payment summary for their clinic.
2. **Kit and payment summary.** Kit price, expected hospital payment and the gap. Action: "Request a quote".
3. **Handover.** The screen says "Quote request sent. We will reply by email within 5 working days." The 5 days is our planning goal.

**When something goes wrong.**

- If a signature fails: "Not signed. Your work is saved. Try again." The record stays open and flagged.
- If a quote request fails to send: "Not sent. Your request is saved. Try again." The "Request a quote" button stays on screen with the same details filled in.

### Accessibility for the real users

- **Low vision.** Spoken words first. Large print and high contrast on every printed or clinic sheet the patient gets.
- **Older hands.** Big buttons with shapes, not touch screens. Arthritis and tremor are common in this age group.
- **Charging by touch.** The charger cradle is shaped so the glasses only sit one way. A voice confirms "Charging."
- **Hearing loss.** Frame buzzes match each spoken message. Volume is set at the first visit. Works with an earpiece.
- **Unsteady gaze.** Every "look straight ahead" message also says how to stop with the round button.
- **Memory.** The help button repeats the last message. No step needs the patient to remember a menu.
- **Language.** The voice language is chosen at the first visit. Which languages come first is not known yet.
- **Clinic staff.** Surgery day check works by barcode scan, so gloved hands touch the screen once. Therapist screens have a dark mode for dim rooms.

### Left out of the first version, and why

- **Walking or street mode.** A signal loss while crossing a road could be dangerous. Reading at home, sitting down, comes first.
- **A phone app.** Many patients cannot use a phone screen. The buttons and voice must work alone first.
- **Patient changes outside the therapist's range.** Safety and simple use matter more than freedom here.
- **Face or text recognition by software.** It adds risk and approval work. It is a later add-on, if ever.
- **Remote tuning from the clinic.** Settings change only in the room, with the therapist present.

### UX guesses we have not tested, and the cheapest test for each

| Guess | Cheapest first test |
|---|---|
| Older patients can learn three shaped buttons in one visit | Foam button mock-ups with 5 low-vision clinic patients; count errors after 10 minutes |
| The spoken error words are clear and calm | Play recordings to 5 patients and 2 carers; ask them to say back what to do |
| Low-vision patients can find the charger and seat the glasses | Hand a mock charger and glasses to 5 low-vision patients; time how long docking takes |
| Holding a button to change brightness is easy with older hands | Foam mock-up with a click counter; 5 patients try to reach a named level |
| A locked home range is not too limiting | Ask 5 low-vision therapists to sort paper cards of settings into "home" and "clinic" |
| Barcode check fits a real theatre routine | Walk through a paper version with 2 theatre nurses during a mock list |
| Frame buzzes can be told apart | A cheap vibrating band with 5 older adults; can they name 3 patterns? |
| Test monitors find the audit view quick | Paper screens with 3 test monitors; time how long one change takes to find |

## 5. First version scope

**In**
- Our light and heat safety check: a computer model that tests glasses settings against eye safety limits.
- Our pulse balance check: a computer model that checks each pulse leaves no charge behind.
- Test records software that aims to meet the US Part 11 rules for electronic records.
- Paper designs of the patient, surgeon and therapist screens, to be tested with real users for clarity (section 4 lists the tests). No screen drawings exist yet; section 4 gives the screens as written steps.

**Out**
- Our own chip and glasses. They wait until the models are reviewed and a chip maker is chosen.
- Any test in animals or people.
- Any sale.

## 6. Path to approval, in plain words

A chip in the eye is in the highest-risk group of devices. The US regulator (FDA) calls this group Class III.

1. **Early meeting with the US regulator (FDA).** Show our plan and safety models. Ask what proof they want.
2. **Bench and animal tests.** Prove the chip is sealed, safe to leave in the body, and stays cool.
3. **A small test in people.** This needs permission from the US regulator (FDA) first.
4. **Humanitarian Device Exemption.** A US route for devices that help small groups of patients. It needs proof of safety and likely benefit. It is only for conditions that affect few people in the US each year. Advanced AMD is common, so whether our patient group would qualify is not known yet.
   A common disease can sometimes still qualify if the device is meant for a narrower group within it.
5. **Premarket approval, the full route.** This is the full US route for high-risk devices. It is an alternative to step 4, not an extra step after it. It needs stronger proof that the device works.
6. **Europe.** A CE Mark is the sale mark in Europe. Our notes name it as a possible route.

**Evidence it needs.** Seal and body-safety tests, heat tests, long-term ageing tests, and pulse balance tests.
Then results from tests in people, with signed records. The exact list is not known yet; the early meeting would tell us.

**Hospital payment.** Hospitals would need Medicare outpatient payment for costly devices to cover the kit and the training.
Our notes name two such payment types: a payment group for device-heavy procedures, and a temporary extra payment for new devices.
Whether either would cover our kit is not known yet.

**Nearest real example.** Science Corp's PRIMA chip is the closest real device. Science Corp's own website reports that it has a CE Mark in Europe.
The website also lists two US regulator (FDA) designations, Breakthrough and Humanitarian Use Device, not approval. We checked it on 18 December 2026. **Public record**
The dates of these designations are not in our records.
Breakthrough means the FDA may review it faster. Humanitarian Use Device means it is meant for a condition that affects few people in the US.
Which condition or patient group that label covers is not checked here.

## 7. Known vs not known yet

| Item | Status | Label |
|---|---|---|
| In a 2025 published study of a similar chip in 38 people with late dry AMD (geographic atrophy), 32 were checked at 12 months. 26 of those 32 read clearly more letters, about 2 more lines on the eye chart. 19 of the 38 had serious side effects, most within 2 months of surgery. No result here is for retinitis pigmentosa | Known | Public record |
| The larger test of Science Corp's PRIMA chip (PRIMAvera) had 38 people with late dry AMD at European eye centres | Known | Public record |
| An earlier US test of the PRIMA chip had 5 people with dry AMD (the common, slow-moving form), and is completed | Known | Public record |
| Our rough keyword count suggests many patents already cover chip seals, the most crowded of three patent areas we scored (our score 76 out of 100). Not a legal search | Our estimate | Our calculation |
| Open room for new patents in chip circuits, the most open of the three areas: 72 out of 100 | Our estimate | Our calculation |
| Our score for how risky tests in people would be: 68 out of 100 (100 is riskiest) | Our estimate | Our calculation |
| About 18 weeks from ordering thin flexible chip parts to delivery, a rough guess; no maker asked; supply risk 86 out of 100 | Our estimate | Our calculation |
| Light power limit for our glasses | Not known yet | |
| How warm the retina gets | Not known yet | |
| Chip size and number of pixels | Not known yet | |
| How long the seal lasts in the body | Not known yet | |
| Whether our chip helps anyone see | Not known yet | |
| Surgery time and training visits for our chip | Not known yet | |
| Which hospital payment would apply | Not known yet | |

**Money examples (Our calculation, examples, not sales):**
- $95,000 per chip and camera-glasses kit; example price, not live. **Our calculation**
- $2,500 a year for the clinic tuning software; example price, not live. **Our calculation**
- $34 million needed before the first sale. **Our calculation**
- 54 months before any money comes in. **Our calculation**
- $85 million a year in sales by year five, as an upper example. **Our calculation**

**Places we might approach (none has agreed to anything):** university eye centres such as Bascom Palmer and Wills Eye,
patient registries such as the Foundation Fighting Blindness, and specialty insurers. Stanford Health Care is named in our notes as a possible test site.
Large device makers that might one day buy such a company: Abbott and Boston Scientific. This is our guess, not a calculation. Neither company has been contacted.

## 8. Top risks and how we would test each cheaply first

| Risk | Cheapest first test |
|---|---|
| The retina overheats from the glasses' light | Run our computer model; ask an outside eye safety expert to check it |
| Surgery harms remaining vision | Study published side effects of similar chip surgery with retina surgeons |
| Pulses leave charge behind and harm tissue | Run our pulse balance model; check it against published limits |
| Body fluid gets into the chip over the years | Soak sample seals in warm salt water and watch for leaks |
| A rival already holds the key patents | A patent search, focused on seals, wireless power and chip circuits |
| A real company's chip reaches the US first | Talk to eye surgeons about what would make them choose a second chip |
| Hospitals are not paid enough to cover the kit | Ask hospital finance teams what payment would cover it |
| Chip makers are slow or few | Ask two makers for quotes and wait times |
| Open, shared recipes for thin flexible chips help rivals start faster | Track who uses them; decide what we keep as our own know-how |

## 9. Milestones, 0 to 18 months (plans, not promises)

Months count from the start of work. The start date is not known yet.

| Months | Plan |
|---|---|
| 0 to 3 | Talk with surgeons, therapists and patients. Run a patent search. |
| 3 to 6 | Finish our light, heat and pulse balance models. Get an outside review. |
| 6 to 9 | First version of the test records software, tried on made-up patient data. |
| 9 to 12 | Get quotes from chip makers. Order sample seals for soak tests. |
| 12 to 18 | Ask for an early meeting with the US regulator (FDA). Decide whether to build our own chip. |

## 10. Open questions for the owner

1. Do we build our own chip, or only the safety and records software that other chip makers could use?
2. Which disease comes first: dry AMD or retinitis pigmentosa?
3. Do we aim first for the US or for Europe?
4. Who is our outside eye safety expert?
5. How much money do we raise for the first 18 months, and from whom?
6. Do we name Science Corp as a rival, a possible customer for our software, or both?
7. Our notes say surgery takes about 60 minutes. That is a planning guess, not measured. Do we use it?

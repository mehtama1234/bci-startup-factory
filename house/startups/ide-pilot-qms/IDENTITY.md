# IDE-Pilot QMS: identity brief

This is our own untested idea, with a working name we made up. The brief sets how its page looks and sounds, inside the shared house style.
Nothing here is a sales, approval or results claim. The US regulator (FDA) has not reviewed this idea.

## 1. What it actually does, in one line

It keeps a thread from each safety requirement of a brain device to its lab test and a named sign-off. Then it seals the threaded records into one bundle.

The one idea only this startup has: **a record is only finished when the thread is tied off and sealed, and any later change visibly breaks the seal.**

## 2. The real user

The head of quality and regulatory work at a young brain-device company, before a first test in people.
They read every line as if an inspector will read it next. They distrust adjectives. They want to know where each claim came from.

## 3. Voice: exact, sober, checkable

- **Exact.** Say the number, the rule name and the person. "3 gaps left", not "a few gaps".
- **Sober.** No excitement, no promises. Say "planned" or "not tested" next to anything that is not done.
- **Checkable.** Every line says where it came from: Public record, Teaching picture, a guess named as ours in the sentence, or "our reading; source not checked here". Our calculation is not used on the page, and the side panel says so.

Writing rules that follow from the voice:

- Headings state a fact or a question a quality lead would ask. No slogans.
- Sentences of 25 words or fewer. Abbreviations explained the first time.
- Status in words, never colour alone: "no test yet", "no sign-off yet", "needs re-check", "seal intact", "seal broken".
- Error and empty states use the same words on the page and in the working sketch.
- Name the source of every figure in plain words, such as "our planning model". Never say "field" or "data" without saying whose.
- Where two figures disagree, give the current one and say which older one we dropped. Never ask the reader to settle it.
- "Built" means only what exists today. Say when there is nothing outside to inspect.
- The side panel defines only the labels the page uses. Its Public record example is a source the page cites: the FDA's final rule, US Federal Register, 2 February 2024.
- An evidence pill goes only where it fits its definition. Claims we have not checked carry "our reading; source not checked here" and no pill.

## 4. Mark: the tied-off thread

- **Idea.** Three small hand-drawn eyelets in a row: requirement, lab test, sign-off. One thread weaves through all three and ends in a small knot. The knot is the seal.
- **Why this and not a shield, tick or letters in a circle.** The work is linking, not protecting. A thread that is cut or pulled shows at once, which is what the seal does.
- **How it is drawn.** Inline SVG, stroke only, `currentColor`, round ends, slightly uneven lines so it reads as drawn by hand. No rust, no raw hex, no gradient, no fill except the wax seal.
- **Wordmark.** "IDE-Pilot QMS" set in the kit's interface face beside the mark, in the same ink.
- **Where it appears.** The same SVG sits at the top of the landing page and on the working trace map (the product screen on the page). The thread shape is also pressed into the wax seal on the trace map.

## 5. Story: the order of the argument

The page argues in the order a quality lead would check a claim:

1. **The claim.** Each requirement threaded to its lab test and a named sign-off (the headline). The first screen also gives the aim (one sealed bundle an adviser can check, not tested) and says the trace-map seal is a page sketch, not the product.
2. **Where a paper trail breaks.** Our reading: a link can fail unseen. Headings here say "we think" where the body hedges.
3. **One record, drawn.** The signature drawing: requirement, test, sign-off, thread, sealed bundle.
4. **Try the thread.** The working trace map: close each gap, seal, change one line, watch the seal break.
5. **Who touches a record.** Lead, engineer, reviewer, adviser in a short path, then two folds only: the quality lead's day and what errors say. The rest stays in the unpublished plan, not on the page.
6. **The deciding question.** Whether the software is itself a medical device. Not known yet.
7. **What has a source and what is still a guess.** Known facts, open gaps and open questions together.
8. **The smallest first version.**
9. **Example prices** (example prices, not live).
10. **How this could fail**, with the cheapest test of each.
11. **Plans for 18 months**, gated on an adviser's written opinion.

## 6. Signature drawing

The bench drawing stays: one record moving from a written requirement, to a lab test, to a sign-off, along a thread, into a sealed bundle.
The sealed bundle is the one rust part, because the seal is the idea only this startup has. Regulator review is drawn as a ghost, because it has not happened. Evidence label: Teaching picture.

## 7. Signature interaction

A working trace map with four made-up requirements. Each starts as two gaps: "no test yet" and "no sign-off yet".

- Attach a test, then sign. Signing is switched off until a test is attached. A signed row names a made-up signer: "Signed: J. Ortiz (made-up reviewer)", so the named sign-off is visible.
- "Seal the bundle" refuses while gaps remain, with the page's own error words: "Not built. N gaps left."
- With no gaps, it seals: a real SHA-256 fingerprint of the records, worked out in the browser by the kit.
- Any later click on a row (removing a test, withdrawing a sign-off) re-works the fingerprint. The seal shows "Seal broken", says which rows changed, and marks the changed characters. Undoing the change back to the sealed records shows "Seal intact" again, because the fingerprint matches.
- "Change requirement 2" edits one line. The seal breaks where it happened: the added words "within one second" in requirement 2 and the changed fingerprint characters are bold and underlined. That sign-off returns to "needs re-check".
- Nothing is saved or sent. No server or account is involved. It uses only the kit's existing fingerprint call.

## 8. Palette and limits

House palette only: coffee, cream, ink. One rust mark on the page: the sealed bundle in the drawing. The trace map uses ink, hatch and dashed lines only.
No contact route yet (owner decision pending). No invented email, form, phone number or booking link.

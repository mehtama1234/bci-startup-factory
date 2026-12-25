/* Signal Desk Guided 4-Step Operator Journey Bar (zero-CDN, pure DOM APIs, WCAG 2.1 AA, 390px-safe)
   Exposes:
     window.sfMountJourney(container, steps)
     window.sfCompleteJourneyStep(container, idx)
*/
(() => {
  const STYLE_ID = "sf-journey-styles";

  const DEFAULT_STEPS = [
    { title: "Configure / Ingest" },
    { title: "Run Live Engine" },
    { title: "Inspect 3D & Evidence" },
    { title: "Export Signed Audit" },
  ];

  function ensureStyles() {
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = `
      .sf-journey-nav {
        background: var(--sd-paper, var(--surface, #fbf7f0));
        border: 1px solid var(--sd-line, var(--border, #d8cfc0));
        border-radius: var(--radius, 10px);
        padding: 12px 14px;
        margin-bottom: 18px;
        box-shadow: var(--shadow, 0 2px 10px rgba(43, 38, 34, 0.06));
        max-width: 100%;
        box-sizing: border-box;
      }
      .sf-journey-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 8px;
        margin-bottom: 10px;
      }
      .sf-journey-heading {
        font-family: var(--font-mono, monospace);
        font-size: 11.5px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: var(--sd-muted, var(--ink-muted, #5a4b41));
        margin: 0;
      }
      .sf-journey-controls {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 8px;
        max-width: 100%;
      }
      .sf-journey-progress {
        font-family: var(--font-mono, monospace);
        font-size: 11.5px;
        font-weight: 700;
        padding: 4px 10px;
        border-radius: 999px;
        background: var(--sd-sand, var(--surface-alt, #ece4d5));
        color: var(--sd-ink, var(--ink, #2b2622));
        border: 1px solid var(--sd-line, var(--border, #d8cfc0));
      }
      .sf-journey-tour-btn {
        min-height: 44px;
        padding: 6px 12px;
        border-radius: 8px;
        border: 1px solid var(--accent, #9a4a22);
        background: var(--accent, #9a4a22);
        color: var(--ds-color-text-inverse, #fbf7f0);
        font-family: inherit;
        font-size: 12.5px;
        font-weight: 700;
        cursor: pointer;
        transition: background 0.15s, border-color 0.15s;
      }
      .sf-journey-tour-btn:hover:not(:disabled) {
        background: var(--accent-strong, #7b3919);
        border-color: var(--accent-strong, #7b3919);
      }
      .sf-journey-tour-btn:focus-visible {
        outline: 3px solid var(--accent, #9a4a22);
        outline-offset: 2px;
      }
      .sf-journey-tour-btn:disabled {
        opacity: 0.72;
        cursor: wait;
      }
      .sf-journey-live {
        position: absolute;
        width: 1px;
        height: 1px;
        padding: 0;
        margin: -1px;
        overflow: hidden;
        clip: rect(0, 0, 0, 0);
        white-space: nowrap;
        border: 0;
      }
      .sf-journey-list {
        list-style: none;
        margin: 0;
        padding: 0;
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 8px;
      }
      .sf-journey-item {
        min-width: 0;
        display: flex;
        align-items: stretch;
      }
      .sf-journey-pill {
        width: 100%;
        min-height: 44px;
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 8px 10px;
        border-radius: 8px;
        border: 1px solid var(--sd-line, var(--border, #d8cfc0));
        background: var(--sd-page, var(--bg, #f3ede2));
        color: var(--sd-ink, var(--ink, #2b2622));
        font-family: inherit;
        font-size: 13px;
        font-weight: 600;
        text-align: left;
        cursor: pointer;
        transition: background 0.15s, border-color 0.15s;
        overflow-wrap: anywhere;
      }
      .sf-journey-pill:hover {
        background: var(--sd-sand, var(--surface-alt, #ece4d5));
        border-color: var(--sd-muted, var(--ink-muted, #5a4b41));
      }
      .sf-journey-pill:focus-visible {
        outline: 3px solid var(--accent, #9a4a22);
        outline-offset: 2px;
      }
      .sf-journey-pill[aria-current="step"] {
        border-color: var(--accent, #9a4a22);
        border-width: 2px;
        background: var(--accent-soft, #ece4d5);
      }
      .sf-journey-pill.is-completed {
        background: var(--steel-soft, #ece4d5);
        border-color: var(--steel, #3a2e26);
        color: var(--steel, #3a2e26);
      }
      .sf-journey-num {
        width: 24px;
        height: 24px;
        border-radius: 999px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        font-family: var(--font-mono, monospace);
        font-size: 12px;
        font-weight: 700;
        background: var(--sd-paper, var(--surface, #fbf7f0));
        color: var(--sd-ink, var(--ink, #2b2622));
        border: 1px solid var(--sd-line, var(--border, #d8cfc0));
      }
      .sf-journey-pill[aria-current="step"] .sf-journey-num {
        background: var(--accent, #9a4a22);
        border-color: var(--accent, #9a4a22);
        color: #ffffff;
      }
      .sf-journey-pill.is-completed .sf-journey-num {
        background: var(--steel, #3a2e26);
        border-color: var(--steel, #3a2e26);
        color: var(--ds-color-text-inverse, #fbf7f0);
      }
      .sf-journey-text {
        min-width: 0;
        line-height: 1.25;
      }
      @media (max-width: 900px) {
        .sf-journey-list {
          grid-template-columns: repeat(2, minmax(0, 1fr));
        }
      }
      @media (max-width: 520px) {
        .sf-journey-list {
          grid-template-columns: 1fr;
        }
      }
    `;
    document.head.appendChild(style);
  }

  function resolveTarget(container) {
    return typeof container === "string" ? document.querySelector(container) : container;
  }

  function normalizeSteps(steps) {
    const src = Array.isArray(steps) && steps.length ? steps : DEFAULT_STEPS;
    return src.map((s, idx) => {
      if (typeof s === "string") {
        return { title: s, idx };
      }
      return {
        title: String(s.title || s.label || DEFAULT_STEPS[idx]?.title || `Step ${idx + 1}`),
        targetId: s.targetId || null,
        onClick: typeof s.onClick === "function" ? s.onClick : null,
        completed: Boolean(s.completed),
        idx,
      };
    });
  }

  function focusTargetElement(targetId) {
    if (!targetId) return;
    const el = document.getElementById(targetId) || document.querySelector(targetId);
    if (!el) return;
    if (typeof el.scrollIntoView === "function") {
      el.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    const focusable = el.matches("button, input, select, textarea, a, [tabindex]")
      ? el
      : el.querySelector("button, input, select, textarea, a, [tabindex]");
    if (focusable && typeof focusable.focus === "function") {
      try {
        focusable.focus({ preventScroll: true });
      } catch (_err) {
        focusable.focus();
      }
    }
  }

  function renderJourneyState(state) {
    const total = state.steps.length;
    const completedCount = state.steps.filter((s) => s.completed).length;
    state.progressEl.textContent = `${completedCount} / ${total} complete`;

    state.buttons.forEach((btn, idx) => {
      const st = state.steps[idx];
      const numEl = state.nums[idx];
      const isActive = idx === state.activeIdx;
      btn.classList.toggle("is-completed", st.completed);
      if (isActive) btn.setAttribute("aria-current", "step");
      else btn.removeAttribute("aria-current");
      btn.setAttribute("data-completed", st.completed ? "true" : "false");
      btn.setAttribute(
        "aria-label",
        `Step ${idx + 1} of ${total}: ${st.title}${st.completed ? " (completed)" : isActive ? " (current)" : ""}`
      );
      numEl.textContent = st.completed ? "✓" : String(idx + 1);
    });
  }

  function announceJourney(state, message) {
    if (state && state.liveEl) {
      state.liveEl.textContent = message;
    }
    if (window.FactoryKit && typeof window.FactoryKit.announce === "function") {
      window.FactoryKit.announce(message, false);
    }
  }

  function clearTourTimers(state) {
    if (!state || !Array.isArray(state.tourTimers)) return;
    state.tourTimers.forEach((tid) => clearTimeout(tid));
    state.tourTimers = [];
  }

  function sfMountJourney(container, steps) {
    ensureStyles();
    const target = resolveTarget(container);
    if (!target) return null;
    if (target._sfJourneyState) {
      clearTourTimers(target._sfJourneyState);
    }

    const normalized = normalizeSteps(steps);
    const nav = document.createElement("nav");
    nav.className = "sf-journey-nav";
    nav.setAttribute("aria-label", "Operator workflow journey");

    const header = document.createElement("div");
    header.className = "sf-journey-header";
    const heading = document.createElement("p");
    heading.className = "sf-journey-heading";
    heading.textContent = "Guided Operator Journey";

    const controls = document.createElement("div");
    controls.className = "sf-journey-controls";

    const progressEl = document.createElement("span");
    progressEl.className = "sf-journey-progress tnum";

    const tourBtn = document.createElement("button");
    tourBtn.type = "button";
    tourBtn.className = "sf-journey-tour-btn";
    tourBtn.textContent = "Auto-Run Guided Tour";
    tourBtn.setAttribute("aria-label", "Auto-Run Guided Tour through all workflow steps");

    controls.append(progressEl, tourBtn);
    header.append(heading, controls);

    const liveEl = document.createElement("div");
    liveEl.className = "sf-journey-live";
    liveEl.setAttribute("aria-live", "polite");

    const ol = document.createElement("ol");
    ol.className = "sf-journey-list";

    const state = {
      steps: normalized,
      activeIdx: 0,
      buttons: [],
      nums: [],
      progressEl,
      tourBtn,
      liveEl,
      tourRunning: false,
      tourTimers: [],
    };

    normalized.forEach((st, idx) => {
      const li = document.createElement("li");
      li.className = "sf-journey-item";

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sf-journey-pill";
      btn.setAttribute("data-step-idx", String(idx));

      const numEl = document.createElement("span");
      numEl.className = "sf-journey-num";
      numEl.setAttribute("aria-hidden", "true");
      numEl.textContent = String(idx + 1);

      const textEl = document.createElement("span");
      textEl.className = "sf-journey-text";
      textEl.textContent = `${idx + 1}. ${st.title}`;

      btn.append(numEl, textEl);
      btn.addEventListener("click", () => {
        state.activeIdx = idx;
        renderJourneyState(state);
        if (st.onClick) st.onClick(idx, st);
        else if (st.targetId) focusTargetElement(st.targetId);
      });

      li.appendChild(btn);
      ol.appendChild(li);
      state.buttons.push(btn);
      state.nums.push(numEl);
    });

    tourBtn.addEventListener("click", () => {
      if (state.tourRunning) return;
      clearTourTimers(state);
      state.tourRunning = true;
      tourBtn.disabled = true;
      tourBtn.textContent = "Running Guided Tour...";
      tourBtn.setAttribute("data-tour-completed", "false");
      announceJourney(state, `Starting guided tour across ${state.steps.length} steps.`);

      const stepDelayMs = 200;
      state.steps.forEach((st, idx) => {
        const tid = setTimeout(() => {
          state.activeIdx = idx;
          renderJourneyState(state);
          announceJourney(state, `Guided tour step ${idx + 1} of ${state.steps.length}: ${st.title}.`);

          if (st.onClick) {
            st.onClick(idx, st);
          } else if (st.targetId) {
            focusTargetElement(st.targetId);
            const targetEl = document.getElementById(st.targetId) || document.querySelector(st.targetId);
            if (targetEl && targetEl.matches("button") && !targetEl.disabled) {
              targetEl.click();
            }
          }
          sfCompleteJourneyStep(target, idx);
        }, idx * stepDelayMs);
        state.tourTimers.push(tid);
      });

      const finishTid = setTimeout(() => {
        state.tourRunning = false;
        tourBtn.disabled = false;
        tourBtn.textContent = "Auto-Run Guided Tour";
        tourBtn.setAttribute("data-tour-completed", "true");
        announceJourney(
          state,
          `Guided tour complete: ${state.steps.length} of ${state.steps.length} steps completed.`
        );
      }, state.steps.length * stepDelayMs + 80);
      state.tourTimers.push(finishTid);
    });

    nav.append(header, liveEl, ol);
    target.replaceChildren(nav);
    target._sfJourneyState = state;
    renderJourneyState(state);
    return state;
  }

  function sfCompleteJourneyStep(container, idx) {
    const target = resolveTarget(container);
    if (!target || !target._sfJourneyState) return;
    const state = target._sfJourneyState;
    const stepIdx = Number(idx);
    if (!Number.isInteger(stepIdx) || stepIdx < 0 || stepIdx >= state.steps.length) return;

    state.steps[stepIdx].completed = true;
    // Advance active pointer to next incomplete step if available
    const nextIncomplete = state.steps.findIndex((s, i) => i > stepIdx && !s.completed);
    if (nextIncomplete !== -1) {
      state.activeIdx = nextIncomplete;
    } else if (stepIdx + 1 < state.steps.length) {
      state.activeIdx = stepIdx + 1;
    } else {
      state.activeIdx = stepIdx;
    }
    renderJourneyState(state);
  }

  window.sfMountJourney = sfMountJourney;
  window.sfCompleteJourneyStep = sfCompleteJourneyStep;
})();

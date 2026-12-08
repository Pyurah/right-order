# Right Order — UI/UX Enhancement Roadmap

Tracks interface and experience work. The product's intent is **formation**: make the user reason
for themselves first, then compare against a fallible, source-grounded analysis. Every item below is
judged against that intent — reduce friction to *entry* and *comprehension* without weakening the
"judgment before authority" method that is the point of the tool.

Status keys: ✅ done · 🔄 in progress · ⬜ planned

Source of this roadmap: a UX critique (2026-12-08) of the live app. Backend resilience work is tracked
in CHANGELOG.md (v1.6.0); this document is UI/UX only.

---

## Phase 1 — Activation & first impression
The payoff (your reasoning vs. a grounded analysis) is currently gated behind ~10 minutes of writing
and never previewed; the home screen offers five competing entry points with no clear primary path.

- ✅ **1.1 Home-screen rework** — one clear primary action, elevate the worked-example as a one-click
  preview of the payoff, demote the three secondary paths under a quiet label. *(shipped v1.7.0;
  pending browser verification)*
- ✅ **1.2 Plain-language on-ramp** — plainer, jargon-free framing; reworded the cryptic step eyebrows
  ("01 / Establish reality" → "Step 1 · Your situation"), aligned the stepper labels, and softened the
  case-screen starting-point prompt. The hero was already plainened in 1.1. *(shipped v1.7.1)*
- ✅ **1.3 Expectation-setting** — a time/shape cue by the home CTA and a "What's ahead" line on the
  case screen, so users know the length and sequence before committing. *(shipped v1.7.2)* Also in
  v1.7.2: home hero widened to align with the card row, section spacing tuned.

## Phase 2 — Flow resilience
A long, effortful flow with in-memory state punishes interruption; the 90-second assessment wait is
dead time.

- ✅ **2.0 Browser back/forward** — History API integration so Back/Forward moves between top-level
  pages; the reasoning flow is a single history boundary (Back exits it; in-page Back buttons step
  within). *(shipped v1.7.0)* Follow-up: per-step history + deep-linking ties into 2.1 below.
- ✅ **2.1 Persist & resume** — the flow is saved to `sessionStorage` on every render and restored on
  load, so a refresh/accidental navigation resumes on the same step with answers intact (clears on tab
  close; never `localStorage`). *(shipped v1.9.0)* Remaining future work: per-step browser
  back/forward within the flow and deep-linkable screen URLs (the flow is still one history boundary).
- ✅ **2.2 Reflective wait state** — the ~90s assessment now shows a waiting screen that re-presents
  the user's own reasoning to reread, with the staged progress notice; success → result, error/cancel
  → a "Back to my judgment" retry. *(shipped v1.8.0)*
- ⬜ **2.3 Input-friction copy** — warmer, guiding validation messages (replace mechanical
  "must contain 30–6000 characters").

## Phase 3 — Comprehension
The conceptual core (the relationship diagrams, the four tenets) is used before it is explained.

- ✅ **3.1 Diagram legibility** — a "How to read these relationships" key on the result page explains
  each edge type (serves/supports/constrained by/in tension with/overrides/undetermined) in plain
  language. *(shipped v1.10.0)*
- ✅ **3.2 Tenets inline context** — each tenet (RG1–RG4) now shows its knowledge-base definition
  inline, above the case-specific analysis. *(shipped v1.10.0)*
- ✅ **3.3 Progressive vocabulary disclosure** — met in combination: plain on-ramp (1.2) front, terms
  introduced with inline glosses where encountered (3.1, 3.2). No separate change needed.

## Phase 4 — Polish & accessibility
- ✅ **4.1 Define `.callout`** — the base `.callout` class had no CSS rule; only `.callout.warning`
  was styled. Added a base rule (mirroring `.note`), `.callout.warning` override preserved, with a
  static-test guard. *(shipped v1.7.3)*
- ⬜ **4.2 Mobile validation** — verify the long textareas + multi-step flow on real mobile; tune.
  *(operator launch check — needs a real device; cannot be validated in the build environment)*
- ✅ **4.3 Empty / loading / offline states** — the status pill distinguishes ready / preparing-sources
  / not-configured; on first run the app polls `/api/config` and auto-upgrades when the corpus finishes
  indexing (with a notice), and the case-screen message distinguishes indexing from not-configured.
  *(shipped v1.11.0)*
- 🔄 **4.4 Accessibility pass** — focus moves to `#main` on each screen change so AT announces new
  content *(shipped v1.10.1)*; full keyboard + assistive-tech review remains an operator launch check
  (needs a real browser; `test_browser.py` is blocked in the build environment).

---

## Changelog of this roadmap
- 2026-12-08: created from UX critique; Phase 1.1 (home-screen rework) started.

# Changelog

## [1.12.0] - 2026-12-10

### Added
- **First-use acknowledgement gate.** On first visit (and until acknowledged), the app shows a
  full-screen notice before any case can be described or AI request initiated. It states that the
  software is experimental and provided without warranty, that outputs may contain errors, and that
  the user is responsible for their own judgments, data, hardware and all costs including AI API
  charges. It links directly to the MIT License and the Project Notice, and requires an explicit
  checkbox ("I confirm that I have read the MIT License and Project Notice…") before the
  "Acknowledge & continue" button enables. The acknowledgement is stored locally in `localStorage`
  (`right-order-acknowledged`); nothing is sent to or retained by the server, and the gate imposes no
  restriction beyond the freedoms granted by the MIT License. While the gate is shown, site navigation
  is suppressed so it cannot be bypassed via the nav, footer, logo or browser history.

### Changed
- **README:** added a prominent "Important — read before installing" liability notice above the
  installation instructions, ZIP-download setup instructions (Code → Download ZIP → extract) as an
  alternative to cloning, and the permanent Realist Guild Discord invitation.
- **Browser tests:** brought `test_browser.py` back in sync with the current UI (home heading and
  worked-example button label had drifted since v1.7), pre-set the acknowledgement in `localStorage`
  via a Playwright init script so the flows run past the new gate, and added `test_acknowledgement_gate`
  covering the disabled-until-checked button, the hidden navigation, the licence/notice links and the
  stored acknowledgement.

## [1.11.1] - 2026-12-08

### Changed
- **Removed internal passage identifiers from the evidence display.** The primary-text evidence
  footer previously ended with the raw `passage_id` (e.g. `SUB-90e774d77a5460`) — a source code plus
  content hash that is meaningless to a reader. It is dropped from both the on-screen footer and the
  exported discussion text; the source title, the "Find in source" quote, the word-offset locator and
  the retrieval date still identify each passage, and the server-side citation check is unchanged. The
  intro line now reads "checked against the retrieved source passages."

## [1.11.0] - 2026-12-08

### Added
- **Clearer empty/loading/offline states + first-run auto-detect** (roadmap 4.3). The live-status
  pill now distinguishes three states instead of collapsing to "Offline practice": "Live AI
  configured" (ready), "Preparing sources…" (backend configured but the primary-text corpus is still
  indexing), and "Offline practice" (no backend configured). On first run, while the corpus indexes,
  the app now polls `/api/config` in the background and, the moment the AI becomes ready, updates the
  status and shows a "Live AI is now ready" notice — no manual reload needed. The case screen's notice
  likewise distinguishes "the AI is still starting — sources are indexing" from "live AI is not
  configured."

## [1.10.1] - 2026-12-08

### Changed
- **Accessibility: focus management on screen change** (roadmap 4.4, partial). Each view swap now
  moves keyboard focus to the main region (`#main`, `tabindex="-1"`), so assistive technology
  announces the new screen instead of the single-page swap happening silently. Full keyboard/screen-
  reader and mobile-device validation (roadmap 4.2, 4.4) remain operator launch checks — they need a
  real browser/device, which the build environment cannot run.

## [1.10.0] - 2026-12-08

### Added
- **Comprehension aids on the result page** (roadmap 3.1, 3.2). The goods/relationships panel now
  has a "How to read these relationships" key explaining each edge type in plain language (serves,
  supports, constrained by, in tension with, overrides, undetermined), so the diagram is legible to
  newcomers. Each of the four tenets (RG1–RG4) now shows its short definition from the knowledge base
  inline, above the case-specific analysis, so the vocabulary is explained where it is used. Together
  with the plain on-ramp (1.2), this delivers progressive vocabulary disclosure (3.3): plain framing
  up front, terms introduced with glosses where encountered.

## [1.9.0] - 2026-12-08

### Added
- **Persist & resume** (roadmap 2.1). The reasoning flow is now saved to `sessionStorage` on every
  render, so an accidental refresh or navigation no longer discards a 10-minute investment — the app
  reopens on the same step (case, a specific question, challenge, judgment, or the finished analysis)
  with every answer intact. Storage is session-scoped: it persists across refreshes on the device and
  clears when the tab closes; it is never written to `localStorage`. The About screen's privacy note
  is updated to describe this. (Per-step browser back/forward within the flow and deep-linkable screen
  URLs remain future work; the flow is still a single history boundary.)

## [1.8.0] - 2026-12-08

### Added
- **Reflective wait state** (roadmap 2.2). The ~90-second assessment (two model passes) previously
  left the disabled judgment form behind a spinner. The flow now shows a dedicated waiting screen
  that re-presents the user's own reasoning — case, answers, challenge, proposal, justification — to
  reread while the analysis runs, reinforcing the "form your judgment first" method. On success it is
  replaced by the result; on error or cancel the staged progress notice explains and a re-enabled
  "Back to my judgment" button allows a retry.

## [1.7.3] - 2026-12-08

### Fixed
- **`.callout` is now styled** (roadmap 4.1). The base `.callout` class had no CSS rule — only
  `.callout.warning` rendered (via `.warning`), so plain callouts (e.g. the worked-example banner)
  showed unstyled. Added a base rule mirroring `.note`; `.callout.warning` still overrides to amber
  (rule ordering verified). A static test now guards the `.callout` rule against future removal.

## [1.7.2] - 2026-12-08

### Added
- **Expectation-setting** (roadmap 1.3). A time/shape cue by the home primary action ("A full case
  takes about 10 minutes — a few questions, then you compare your reasoning with the analysis") and
  a "What's ahead" line on the case screen naming the sequence, so users know the length and shape
  before committing to the flow.

### Changed
- **Home hero width & spacing.** The hero text now fills the full content column so its right edge
  aligns with the card row below (it previously sat in a narrower ~700–750px column, which read as a
  compressed block above the full-width cards). The "Other ways to begin" section is wrapped and its
  gap tightened, and the hero explainer line has breathing room above it.

## [1.7.1] - 2026-12-08

### Changed
- **Plain-language on-ramp** (roadmap 1.2). The cryptic flow step eyebrows are reworded to a
  consistent "Step N · plain phrase" scheme: "01 / Establish reality" → "Step 1 · Your situation",
  "03 / Test your reasoning" → "Step 3 · Test your reasoning", "04 / Independent judgment" →
  "Step 4 · Your judgment", "05 / AI-assisted assessment" → "Step 5 · The analysis". The stepper
  labels align ("Case" → "Situation", "Assessment" → "Analysis"), and the case-screen starting-point
  prompt is plainer and more inviting ("Optional: not sure where to start? Begin from a concern you
  already hold"). The result page's earned domain vocabulary (the four tenets, the goods and their
  relationships) is intentionally unchanged.

## [1.7.0] - 2026-12-08

### Added
- `docs/roadmap.md` — a UI/UX enhancement roadmap (activation, flow resilience, comprehension,
  polish/accessibility), driven by a UX critique of the live app.
- **Browser back/forward navigation.** The app previously swapped views without using the History
  API, so the browser Back button did nothing (or left the site). Navigating between the top-level
  pages (home, worldviews, principles, practice, about, worked example) now pushes history and is
  restored on Back/Forward; entering the reasoning flow is a single history boundary, so Back exits
  the flow to the page you came from while the in-page Back buttons still step through it.

### Changed
- **Home screen reworked for clearer activation** (roadmap 1.1). One obvious primary action
  ("Examine a problem"); the worked example is elevated to a one-click preview of the payoff with an
  explainer line ("a finished case shown side by side with the analysis — about a minute to read");
  the three secondary entry points are grouped under a quiet "Other ways to begin" label and demoted
  (card headings `h2`→`h3`). Hero copy is plainer and less jargon-heavy ("Think a hard case through —
  your judgment first." instead of "Learn to put goods in their proper order."). The educational
  disclaimer now uses the styled `.note` class instead of the unstyled `.callout`.
- **Consistent content width across screens.** The reasoning-flow screens (case, questions,
  challenge, judgment) were constrained to a 760px `.compact` column while home, result, and the
  other pages fill the full ~1060px `main` width — so the layout visibly narrowed when entering the
  flow. `.compact` now matches `main`, so the body column is consistent throughout.

## [1.6.0] - 2026-12-08

### Added
- **Model-agnostic resilience layer.** Structured-output enforcement varies by backend (OpenAI
  enforces `json_schema`; Ollama uses `format`; generic openai-compatible servers vary; a
  harmonizing proxy may drop it entirely), so the previous all-or-nothing schema gate effectively
  locked the app to one well-behaved model. The pipeline now separates two tiers: **hard integrity**
  (every shown principle grounded in a real retrieved passage via a verbatim anchor; the suggested
  order never endorses an unjust `overrides`) and **soft structure** (richness/formatting). A new
  `providers.coerce_to_schema` shapes any model's output to the schema — defaulting missing fields,
  dropping unknown keys and malformed items — on every transport, so a strong model yields a rich
  assessment and a weaker/faster one yields a thinner but still-grounded assessment instead of an
  error.
- **Completeness note.** When a result comes back thin (citations dropped as unverifiable, sections
  empty, or a status/diagram inconsistency), the UI now shows an unobtrusive "Limited assessment"
  note listing what was omitted, so degradation is visible rather than silent. Backed by a new
  structural `completeness` field on the assessment (counts + omitted-section names only; no case
  text).
- **Ungrounded-floor diagnostics.** When the hard floor rejects (no principle grounded), an
  `assessment.ungrounded` error log now records structural counts and `drop_reasons`
  (`unknown_passage`, `empty_note`, `anchor_length`, `anchor_not_verbatim`, `over_budget`) so the
  operator can tell whether a model cited nothing, cited unreal passages, or paraphrased instead of
  quoting verbatim — i.e. whether the failure is prompt-fixable or a model limitation.
- **Model qualification tooling.** `smoke_live.py` now takes `--case <id|path>` (reusing
  `eval_cases.json` scenarios or a JSON file) and prints a one-line QUALIFICATION summary (status,
  grounded principles, citations kept/dropped, drop_reasons). Together with `evaluate.py`, this lets
  an operator qualify a model's grounding ability *before* live use rather than discovering the
  floor during a session; `.env.example` documents the capability requirement and the check.

### Changed
- Soft-structure checks in `assess_validate` now **coerce or drop** rather than reject the whole
  assessment: an invalid/missing `status` becomes "insufficient information"; tenets are kept as-is
  (no longer required to be exactly four); duplicate/empty goods are dropped; malformed diagram
  edges are dropped; `overrides` edges are stripped from the suggested order; unverifiable evidence
  items are dropped; status-consistency contradictions are logged as notes, not fatal.
- **Cleaner assessment prose.** Internal reference identifiers the model sometimes bled into display
  text (passage ids such as `RE3-426fa7a54bd966`) are now stripped from every prose field, with the
  leftover debris (empty parentheticals, dangling connectors) tidied. The primary and review prompts
  are hardened to keep ids out of prose and to make the reviewer return the final assessment
  directly rather than narrating its audit ("the candidate … has been revised").
- `providers.validate_schema` (strict, path-pinpointing validator) is replaced by
  `coerce_to_schema`. `SchemaError` is retained but now signals only an unsupported-schema
  programming error, never a model-data problem.

### Unchanged (hard integrity floor)
- Every principle shown is still grounded in a genuinely retrieved passage via a verbatim anchor;
  cited `passage_id`s must be real; no unjust override is ever endorsed in the suggested order. An
  assessment with **zero** grounded principles is still rejected — the one legitimate failure.

## [1.5.4] - 2026-12-08

### Fixed
- **Stray model-invented fields no longer discard an assessment.** The model (seen with Haiku)
  added a top-level key the schema doesn't define — `$: unexpected key(s) ['response_to_objection']`
  — and the `additionalProperties: false` constraint rejected the entire result. Since the
  `json_schema` constraint never reaches the model through the harmonizing proxy, `validate_schema`
  now **drops unknown keys** (at every object depth) rather than failing, returning a cleaned copy.
  Missing required keys, wrong types, and disallowed enums are still rejected (with the pinpointing
  path diagnostic). All downstream guarantees are re-checked on the cleaned structure.

## [1.5.3] - 2026-12-08

### Fixed
- **An invented principle ID no longer discards a whole assessment.** The model occasionally
  cites a principle `id` (or evidence `principle_id`) outside the 21 knowledge-base IDs — a
  single bad entry among a dozen valid ones was failing strict enum validation and throwing away
  the entire (expensive, ~90s) assessment with `$.principles[N].id: value is not one of the 21
  allowed options`. Those enum constraints were post-hoc only (gateways that harmonize to another
  backend drop `json_schema`, so the constraint never reaches the model anyway). Unknown principle
  IDs are now **dropped** rather than fatal, mirroring the 1.4.7 ungrounded-principle behavior.
  The anti-fabrication guarantees are unchanged: evidence `passage_id` must still be a genuinely
  retrieved passage (strict), anchors must still be verbatim, and **every principle shown must
  still be grounded in a retrieved passage** — so no fabricated reference can survive, and an
  assessment with no valid grounded principle is still rejected.

## [1.5.2] - 2026-12-08

### Changed
- **Schema-validation failures now pinpoint the offending field in the logs.** Previously every
  structured-output mismatch logged (and showed) the same opaque "AI response failed schema
  validation". The validator now raises a `SchemaError` whose message names the exact JSON path
  and the kind of violation — `$.alternatives[0]: unexpected key(s) ['rationale']`,
  `$.reflection: missing required key(s) [...]`, `$.status: value is not one of the N allowed
  options`, `$.goods[2].name: expected string, received NoneType` — written to the `ai.call`
  error log for the operator. The message is **structural metadata only** (paths, key names,
  types, enum counts); it never contains model-generated values or case content, preserving the
  logging privacy guarantee. End users still see the generic message.

## [1.5.1] - 2026-12-08

### Fixed
- **Citation-anchor matching now forgives internal punctuation.** The verbatim-quote guard that
  grounds every cited principle in a retrieved passage was rejecting *valid* quotes when the model
  dropped or altered punctuation *inside* the phrase (e.g. the model's `the just then is the
  lawful` vs the source's `the just, then, is the lawful`). Normalization now neutralizes all
  punctuation (not only smart quotes, dashes and the ellipsis) to spaces before matching. The
  anti-fabrication guarantee is unchanged and still enforced: word **identity and order** are
  preserved, so a fabricated, paraphrased, reordered or omitted-word quote still fails. New tests
  cover internal-punctuation tolerance and reordered-word rejection.

## [1.5.0] - 2026-12-08

### Added
- **Private-network providers may now use a bearer key over plain HTTP.** The HTTPS
  requirement for bearer-authenticated endpoints now exempts all loopback and RFC 1918 /
  IPv6 ULA addresses (e.g. `192.168.x.x`, `10.x.x.x`, `172.16–31.x.x`), not just
  `127.0.0.1`/`localhost`/`::1`. A bearer key over HTTP to a *public* host is still rejected.
  This supports self-hosted gateways (e.g. a Hyperspace LLM Proxy) running on another machine
  on the local network.

### Fixed
- **Tolerant structured-response parsing.** Some OpenAI-compatible gateways that multiplex to a
  different backend silently drop the `response_format`/`json_schema` constraint, so the model
  returns the JSON object wrapped in a ```` ```json ```` fence or preceded by prose — which the
  strict `json.loads` rejected ("AI returned an invalid structured response"). Responses are now
  parsed strictly first, then recovered by extracting the first complete top-level `{…}` object
  (string/escape-aware, so braces inside values don't fool the scan). Both the streaming and
  non-streaming paths share this logic. Unrecoverable output is still rejected with no result
  accepted.

## [1.4.7] - 2026-12-03

### Changed
- When the model lists a principle it never grounds in a retrieved passage, that principle is
  now **dropped from the output** rather than failing the whole assessment ("Every applied
  principle needs retrieved textual support"). The user-facing guarantee is unchanged and still
  enforced — **every principle shown is backed by a retrieved passage** — but one ungrounded
  principle among several no longer discards the entire (expensive) assessment. If *no* principle
  is grounded, the assessment is still rejected.

## [1.4.6] - 2026-12-03

### Changed
- Citation validation made robust to false rejections, with the anti-fabrication guarantees
  preserved. A live capture showed two model/corpus quirks that were rejecting *valid*
  assessments:
  - **Anchor matching** now compares the quote to the source after conservative normalization
    (case, whitespace, smart quotes/dashes/ellipsis, and the stray `�` replacement char that
    source-decoding left in the corpus). The words must still appear, in order, in the retrieved
    passage — a fabricated quote still fails — but a real quote is no longer rejected over a
    sentence-initial capital or a corpus encoding artifact. (The failing case: model quoted
    "the just, then, is the lawful…" vs. the source's "The just, then…".)
  - **Evidence→principle cross-reference** no longer requires an evidence item's principle to
    also appear in the model's `principles` list (the same cosmetic inconsistency as the
    diagram edges). The meaningful direction is kept and now checked as a subset: **every
    applied principle must still be grounded in a retrieved passage.**

### Unchanged (still strict)
- A cited passage must be one actually retrieved (no invented sources); the quote's words must
  be present in that passage; principle IDs must be real knowledge-base ids; the suggested order
  cannot contain an unjust override; a claimed inversion must be shown as an override edge.

### Notes
- The `�` artifacts are in the stored corpus (`corpus.py` decoded some source bytes with
  `errors='replace'`); normalization handles matching, but re-fetching cleaner source editions
  would remove them at the root. 57 → 62 tests.

## [1.4.5] - 2026-12-03

### Changed
- Relaxed the diagram-edge validation: an edge endpoint no longer has to be an **exact** match to a
  name in the `goods` list. A live capture showed the model routinely phrases a good more granularly
  in an edge than in the goods list (e.g. goods list `"Justice to the harmed group"`, edge
  `"Objective justice"`), which made the strict match reject almost every complex assessment with
  `"AI diagram contains an invalid relationship."` Edges now require only non-empty endpoints and no
  self-loop (case-insensitive). This is **not** one of the grounding safeguards — the anti-hallucination
  guards are unchanged and still enforced: principle IDs must exist in the knowledge base, every
  applied principle must be tied to a retrieved passage, quote anchors must appear verbatim in the
  source, the suggested order cannot contain an unjust override, and a claimed inversion must be shown
  as an override edge.

### Notes
- The remaining strict guards (verbatim anchors, principle↔passage support) are intentional and must
  hold; if a specific model trips them repeatedly, that is a model-fidelity signal to address at the
  model layer (lower reasoning effort, disable speculative decoding for exact quotes, or a more capable
  model — measure with `evaluate.py`), not by loosening the safeguards. 56 → 57 tests.

## [1.4.4] - 2026-12-03

### Fixed
- **Pin `temperature: 0` on the openai-compatible path.** It was the only backend that never set
  a sampling temperature, so it inherited the model server's chat default (e.g. 1.0 in the Hermes
  preset). High-temperature decoding on a structured, grounded task produces inconsistent output —
  diagram edges naming a good slightly differently from the `goods` list ("AI diagram contains an
  invalid relationship"), over-long Socratic questions, and rambling that truncates the assessment.
  Pinning greedy decoding (matching what the Ollama path already did) makes the structured output
  far more consistent and is the common remedy for the intermittent final-step failures. The
  OpenAI direct (Responses API) path is unchanged.

### Notes
- Pair this with a lower model **reasoning effort** for the best result: fewer thinking tokens plus
  deterministic decoding make assessments both reliable and faster. 56 tests pass.

## [1.4.3] - 2026-12-03

### Changed
- The assessment/review output-token budget is now configurable via `AI_MAX_OUTPUT_TOKENS`
  (default raised 10000 → 16000; range 2000–60000), stored per provider so a `REVIEW_`-prefixed
  reviewer can set its own. A reasoning model spends part of the budget on hidden thinking before
  the structured JSON; at 10000 that could truncate (`finish_reason: length`) and the response
  was correctly rejected with "AI declined or did not complete its response." The larger default
  plus the knob give room to finish. Questions/follow-up keep their small 2200 budget.

### Notes
- The cheaper and faster remedy for truncation is lowering the model's **reasoning effort** on the
  model server (fewer thinking tokens means the assessment fits a smaller budget and every call is
  faster). Raising `AI_MAX_OUTPUT_TOKENS` lets a high-effort model finish but can make generations
  longer. Documented in `.env.example`. 55 tests pass (adds budget-config tests).

## [1.4.2] - 2026-12-03

### Changed
- An AI-generated Socratic question or follow-up that exceeds the length ceiling is now
  **truncated at a word boundary (with an ellipsis) instead of rejected**, so a verbose or
  reasoning model can no longer fail the whole questions stage on length — the previous hard
  cap produced intermittent "Follow-up must contain 10–N characters" errors. A near-empty
  generation is still rejected (a genuine failure worth retrying). New `server.ai_text()`
  helper applies this to the guided questions and the follow-up; user-entered fields keep
  their strict `clean()` bounds.
- The questions and follow-up prompts now ask for a single concise sentence, so truncation
  rarely triggers and the questions read better.

### Notes
- Design rationale: the AI-generated question is scaffolding, not graded content, so it
  degrades gracefully rather than erroring. This supersedes both simply removing the cap
  (which would let a runaway model bloat the UI and the signed token/payloads) and relying on
  the prompt alone (which models follow unreliably). 53 tests pass (adds a truncation-helper
  unit test).

## [1.4.1] - 2026-12-03

### Fixed
- **Completing the questions stage could fail with "Follow-up must contain 10–500
  characters."** The AI-generated guided questions and follow-up were capped at 500
  characters, but a verbose/reasoning model routinely produces a ~450–550-character
  Socratic question, so the stage failed intermittently. Raised the ceiling for both
  AI-generated questions and the follow-up to 800 characters (`server.py`). User-entered
  fields are unchanged.
- Streaming reader (`providers.stream_content`) now decodes the byte stream with an
  incremental UTF-8 decoder instead of per-line `errors='replace'`, so a multi-byte
  character split across read boundaries is reassembled rather than mangled. It also
  terminates the stream on a `finish_reason` (not only on `data: [DONE]`), so a server
  that omits the terminator can no longer leave the read blocking until the idle timeout.

### Notes
- A separate replacement-character (`�`) artifact observed with llama.cpp **speculative
  decoding** originates in the model server (a split multi-byte token), not the client, and
  is unaffected by the decoder change. If quoted source characters matter for anchor
  verification, disable speculative decoding on the model server. Tests 52 → 53.

## [1.4.0] - 2026-12-03

### Added
- **Optional second-model (heterogeneous) review.** The independent review pass can now use a
  different model than the draft, reducing the risk that both passes share the same systematic
  error. Configure via `REVIEW_`-prefixed env vars (`REVIEW_AI_PROVIDER` + the matching keys for
  that backend); `providers.load_provider` gained a `prefix` parameter and a new
  `load_reviewer()`. Leaving `REVIEW_AI_PROVIDER` blank keeps the single-model default (the
  primary model reviews its own draft). The About screen / `/api/config` now reports whether a
  reviewer is configured.
- **Graceful degradation:** if a configured reviewer fails at request time, the review retries
  on the primary model and logs `review.degraded`, so availability is never tied to the
  reviewer. The draft is always produced by the primary backend.
- **`evaluate.py` + `eval_cases.json`** — a billable, operator-run live evaluation harness that
  runs known cases (from `EVALUATION.md`) through the configured model and scores whether it
  classifies each case correctly (status and inversion detection). Supports running a subset by
  id and exits non-zero on any failure so it can gate a release. Measures a model's judgment,
  not citation validity (which is already enforced) — not proof of correctness.

### Changed
- `server.ai()` accepts an optional `provider` argument; `grounded_assessment` routes the review
  call through the reviewer when configured. `server.py` `VERSION` → `1.4.0`.
- `.env.example` documents the `REVIEW_*` block; README adds "Second-model review" and
  "Evaluating a model's fidelity" sections.
- Tests 45 → 52: reviewer configuration/selection/fallback/degrade and offline eval scoring.

## [1.3.0] - 2026-12-03

### Added
- Streaming transport for the self-hosted AI backends (`providers.py`). The
  `openai-compatible` (SSE) and `ollama` (NDJSON) paths now request `stream: true`
  by default and read the response incrementally via a new `stream_content()`
  function. `AI_TIMEOUT_SECONDS` consequently acts as an **inactivity timeout**
  (maximum silence between chunks) rather than a total deadline, so a slow local
  model no longer times out while it is still producing output — while a stalled
  connection is still caught after that interval. Content is accumulated and then
  validated by the same `json.loads` + `validate_schema` tail, so structured-output
  guarantees are unchanged.
- `AI_STREAM` env var (default `1`). Set `0` to restore a single non-streaming
  request with one total deadline, for a gateway that does not support streaming.
  The OpenAI direct (Responses API) path is unchanged and always non-streaming.
- Provider streaming tests in `test_providers.py` (delta accumulation, SSE/NDJSON
  truncation and refusal, and the non-streaming fallback). Test count 42 → 45.

### Changed
- `.env.example` and README (AI-configuration sections 2 & 3): document the
  inactivity-timeout semantics and `AI_STREAM`.
- `server.py` `VERSION` → `1.3.0`.

## [1.2.0] - 2026-12-03

### Added
- Structured JSON logging (`logging_setup.py`, stdlib only — no new dependencies).
  One JSON object per line to stderr, plus an optional rotating file when
  `RIGHT_ORDER_LOG_FILE` is set; verbosity via `RIGHT_ORDER_LOG_LEVEL` (default
  `INFO`). Per-request correlation IDs (via `contextvars`) are threaded through
  the server and returned in error response bodies for support correlation.
- Logged operational events: server start, corpus download/ready, each AI call
  (stage, provider, model, latency, outcome), assessment status + retrieval
  counts, rate-limit blocks, and request errors. Error-level AI and corpus events
  carry `actionable` / `suggestion` / `severity_reason` fields for automated triage.
- `test_logging.py` (5 tests, 37 → 42 total), including a **privacy regression
  test** that drives a full mocked assessment with sentinel strings and asserts
  none reach the logs.
- `RIGHT_ORDER_LOG_LEVEL` and `RIGHT_ORDER_LOG_FILE` documented in `.env.example`
  and a new README "Logging" section.

### Changed
- `production.py`: a SQLite lock timeout under heavy concurrent reservations now
  logs and returns `503` (retryable) instead of a generic `500`. Rate-limit
  blocks and request errors log the hashed, non-reversible client id (never the
  raw IP) for abuse diagnosis. Preflight failures log at `CRITICAL` before raising.
- `server.py`: lifecycle and corpus `print()`s replaced with structured logs. The
  human-readable "Right Order: http://…" ready line is retained (VS Code's
  `serverReadyAction` matches it). `VERSION` → `1.2.0`.

### Privacy
- Logs never contain case text, question answers, proposals, justifications, AI
  prompt inputs, AI response bodies, retrieved passage text, or raw IP addresses.
  This is enforced by design (callers pass only pre-approved fields) and guarded
  by the `test_logging.py` privacy regression test.

## [1.1.0] - 2026-12-03

### Added
- Cancel button and a 30-minute dead-socket timeout on every AI request
  (`app.js`). A hung or slow provider no longer traps the UI with no escape;
  the user can cancel and keep their answers. The timeout is deliberately long
  (beyond a worst-case two-call assessment at the max 600s provider timeout) so
  it never aborts legitimate slow local-model work — the Cancel button handles
  user-initiated stops.

### Changed
- Progress indicator no longer floods screen readers: the elapsed-seconds counter
  is `aria-hidden` and updated in place, and the stage message is rewritten only
  when it actually changes, so the `aria-live` region announces each stage once
  instead of every second (`app.js`).
- `corpus.py`: the parsed corpus is now cached and invalidated by the cache
  file's mtime, and the tokenized BM25 structures are cached by the parsed dict's
  identity. Requests no longer re-read from disk or re-tokenize the whole corpus
  on every call. A lock serializes reloads against the background refresh.
  `retrieve()` still routes through `load()`, preserving the public contract.
- `production.py`: simplified the quota cost to `2 if assessment else 1` with a
  comment documenting that every POST (independent-mode navigation included)
  intentionally reserves at least one unit to limit abuse. Removes the misleading
  dead `int(mode=='guided')` branch that `max(1, …)` already overrode.

### Fixed
- `server.py`: `.env` is now read with `encoding='utf-8-sig'`. A BOM-prefixed
  `.env` (common when saved by Notepad or PowerShell on Windows) previously left
  a BOM on the first variable name, silently dropping it — e.g. `OPENAI_API_KEY`
  would never be seen and the app ran in offline mode with no obvious cause.
- `corpus.py`: `sources.json` is now read with `encoding='utf-8'` (the one JSON
  read missed by the earlier encoding fixes); it would mojibake or crash on a
  non-ASCII source title under the Windows cp1252 locale.
- `corpus.py`: the atomic cache swap retries on Windows `PermissionError` (a
  reader holding the file open can otherwise make `replace()` fail and discard a
  freshly downloaded corpus).
- `START-WINDOWS.bat`: the git auto-update now checks it is inside a work tree
  first (matching `start.sh`), so ZIP-download users without a `.git` folder no
  longer see a misleading "Could not update" message.
- `.vscode/settings.json`: `files.exclude` glob corrected from `data/` to `data`
  so the folder is actually hidden.

## [1.0.7] - 2026-12-03

### Fixed
- Loading indicator was unstyled — no box, no spacing between the spinner,
  message and elapsed counter, and the counter was not right-aligned. The v1.0.3
  edit that added `.update-notice` dropped the `.progress-notice{` selector,
  orphaning its declarations so the browser discarded them (braces stayed
  balanced, so the breakage was invisible to a brace check). Restored the selector.

### Added
- `test_static.py`: new `test_dynamic_css_classes_have_rules` check verifies that
  every CSS class rendered by `app.js` (`progress-notice`, `progress-spinner`,
  `progress-msg`, `progress-elapsed`, `update-notice`) has a matching rule in
  `style.css`, guarding against a dropped-selector regression.

## [1.0.6] - 2026-12-03

### Fixed
- **Critical:** `static/app.js` failed to parse, leaving every page stuck on
  "Loading the reasoning tool…". The v1.0.3 edit that added the update-check
  functions accidentally deleted the `function about(){` declaration, leaving an
  orphaned `show('about', …)` statement with an unmatched `}`. Restored the
  declaration. (The break went unnoticed in v1.0.4/v1.0.5 because the browser was
  not reloaded between those releases.)
- `server.py`: `VERSION` constant was left at `1.0.3` through the 1.0.4 and 1.0.5
  releases; bumped to match the tag. The in-app update banner was therefore firing
  against itself.

### Added
- `test_static.py`: front-end asset guard that runs `node --check` on `app.js`
  (skips cleanly when Node is absent), verifies required static files exist, and
  confirms `index.html` references the JS/CSS. Wired into the VS Code *Run Tests*
  config and *Run All Tests* task. Test count: 33 → 36.

## [1.0.5] - 2026-12-03

### Fixed
- `.vscode/launch.json`: replaced the Python-side 0.5s open-browser timer with
  VS Code's `serverReadyAction` on all three server configs. The debug adapter's
  own startup overhead made the timer fire before the HTTP server was accepting
  connections, leaving the browser on "Loading the reasoning tool…". VS Code now
  watches the terminal for the server's ready line and opens the browser only once
  it is reachable. `RIGHT_ORDER_NO_BROWSER=1` added to all server configs so
  Python's timer does not compete.

## [1.0.4] - 2026-12-03

### Added
- `.vscode/launch.json`: seven run/debug configurations —
  *Run Right Order*, *Debug Right Order* (browser suppressed for clean
  debugging), *Debug Right Order (all code)* (justMyCode off for stepping
  into stdlib/providers), *Run Tests*, *Debug Test (current file)*,
  *Index Corpus*, and *Smoke Test* (labelled billable).
  All configs load `.env` automatically via `envFile`.
- `.vscode/tasks.json`: *Install Requirements*, *Index Corpus*,
  *Run All Tests* (default test task), *Check for Updates* (git pull).
- `.vscode/settings.json`: unittest discovery enabled, `__pycache__` and
  `data/` hidden from the file explorer, 100-char ruler.

## [1.0.3] - 2026-12-03

### Added
- In-app update notification: on startup the app queries the GitHub tags API
  (`api.github.com/repos/Pyurah/right-order/tags`) and shows an amber banner with
  a link to the release notes if a newer version is available. Fails silently when
  offline. Version is displayed in the About screen.
- Launcher auto-update: `START-WINDOWS.bat` and `start.sh` now run `git pull
  --ff-only` before installing requirements if git is available, so code and any
  new dependencies are updated before the server starts.

### Changed
- CSP `connect-src` extended to include `https://api.github.com` in both
  `server.py` and `production.py` to allow the in-app version check.
- `server.py` and `production.py`: expose `version` field in `/api/config`.

## [1.0.2] - 2026-12-03

### Added
- Live progress indicator during AI calls: shows a stage-specific status message
  and an elapsed-seconds counter that updates every second. Messages are tailored
  per endpoint (`/api/questions`, `/api/followup`, `/api/assessment`) and progress
  through meaningful stages (e.g. "Retrieving passages…", "First AI call…",
  "Running independent review…", "Taking a while — model may be warming up").
  The notice sticks to the top of the viewport while scrolling so it stays visible.

## [1.0.1] - 2026-12-03

### Fixed
- `corpus.py`: `read_text()` now passes `encoding='utf-8'`, preventing a silent
  `UnicodeDecodeError` on Windows where the default locale is cp1252. The corpus
  cache was being written as UTF-8 (fixed in v1.0.0) but read back with the system
  locale, causing the corpus to appear empty on every startup.

## [1.0.0] - 2026-12-03

### Added
- `providers.py`: multi-provider AI transport supporting OpenAI (Responses API), generic OpenAI-compatible Chat Completions, and native Ollama
- `start.sh`: macOS / Linux launcher with Python detection, OS-specific install instructions, and automatic requirements install
- Automatic `.env` loading in `server.py` — no manual environment variable setup required for local use
- Automatic corpus download on first startup when fewer than 5 sources are indexed — server and browser open immediately while indexing runs in the background
- Python availability check in both launchers with actionable install instructions if missing

### Changed
- `START-WINDOWS.bat`: now detects Python, installs requirements via pip before starting the server, and cross-references `bash start.sh` for non-Windows users
- `providers.py`: loopback addresses (`127.0.0.1`, `localhost`, `::1`) are exempt from the HTTPS requirement when an API key is configured, enabling authenticated local servers over HTTP

### Fixed
- `corpus.py`: `write_text()` now passes `encoding='utf-8'`, preventing a `UnicodeEncodeError` on Windows systems where the default locale encoding is cp1252

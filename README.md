# Right Order — Realist Guild
## Developer handover — three AI backends | 3 December 2026

A mobile-friendly web application for learning and exercising classical realist practical reason. This package contains the implementation, philosophical framework, curated source registry, automated corpus builder, provider-independent API reasoning and independent review, interface, deployment configuration and acceptance tests. It is not a publicly deployed service or a certification of philosophical correctness. Do not expose it publicly until the launch checks below pass.

## Product behavior
A visitor opens a public HTTPS link, optionally explores a worldview bridge, describes a case, answers five Socratic questions and a tailored challenge, then independently proposes and justifies an action. A signed server-side completion gate must be satisfied before the assessment API can run. Guided mode adapts questions to the case; independent mode uses neutral fixed prompts. The tool retrieves primary-text passages, generates a structured assessment and has a second model call critique and revise it. The comparison diagrams show relationships, including unjust overriding, without assigning numerical rankings. The result states uncertainty, reasons, source anchors, moral constraints, alternatives, a counterexample and changed circumstances. The user can revise and repeat, print or export an editable discussion summary and open the Guild's configured private Discord channel. The app does not grant Discord access, post private information automatically or establish consensus as truth.

## Deploy (operator only)
Use a Linux VPS or Docker-capable single-instance host with persistent storage, outbound HTTPS, ports 80/443, DNS control, Docker Engine and Compose v2. Point a DNS A/AAAA record at the host. A browser visitor needs none of these things. The supplied Caddy proxy obtains TLS automatically when the domain resolves and ports are reachable. Do not run `server.py` on a public interface.

1. Extract this folder. Copy `.env.example` to `.env`. Fill in the chosen hostname and matching HTTPS origin, your selected AI backend (see AI configuration below), actual Discord channel URL, and a random signing secret (e.g. `python3 -c 'import secrets; print(secrets.token_hex(32))'`). Never commit `.env`.
2. `docker compose build app`
3. `docker compose run --rm --no-deps app python corpus.py` — downloads and indexes configured online texts into the persistent volume. Inspect the reported unavailable sources. Repeat after any temporary network failures. The registry includes 31 source sections; confirm each URL resolves to the intended text, and confirm the applicable rights and access terms before indexing a translation or edition. Remove entries you cannot lawfully process and rebuild a clean corpus if necessary. The app uses a curated collection, not an exhaustive library of every classical realist thinker. The modernized Reid edition is explicitly identified. No full online text or modern translation is redistributed in this ZIP.
4. `docker compose run --rm --no-deps app python -m unittest -v test_workflow test_production test_providers test_static test_logging`
5. `docker compose run --rm --no-deps app python smoke_live.py` — performs two live model calls against the corpus (billable if using a paid API); inspect the resulting citations and judgment. The output is educational, not proof of correctness. A guided case normally uses four model calls (questions, follow-up, draft, review); independent cases use two. Set provider project budget alerts and limits where supported, in addition to the application quota. Commercial API fees are separate from ChatGPT subscriptions. Self-hosting has hardware, electricity and maintenance costs.
6. `docker compose up -d` and `docker compose ps`. Verify `https://YOUR_DOMAIN/healthz` and home screen. Check the browser workflow below and review the evaluation cases in `EVALUATION.md`. Then distribute the HTTPS URL. The public application allows anonymous access; no user account or ChatGPT subscription is required. Discord membership is managed separately by the Guild.

## AI configuration — choose one of three backends

The operator selects `AI_PROVIDER` in `.env`, never the visitor. All three use the identical philosophical prompts, corpus retrieval, completion gates, draft/review workflow, local schema validation, citation and graph checks. There is no automatic failover, so cases are not silently transmitted to another provider. No credentials or internal endpoints are returned to the browser. The About screen identifies the configured provider and model. A working configuration is not proof of philosophical competence: qualify each model using the evaluation cases and a real end-to-end smoke test before public use.

### 1. Direct OpenAI

```dotenv
AI_PROVIDER=openai
OPENAI_API_KEY=YOUR_PROJECT_KEY
OPENAI_MODEL=gpt-5-mini
AI_TIMEOUT_SECONDS=110
```

Uses the official Responses API (`https://api.openai.com/v1/responses`) with JSON Schema structured output and `store=false`. The named model is the existing default, not a recommendation that it is the best or a guarantee of current availability. Use a model supported by your API project. OpenAI billing is separate from ChatGPT subscriptions. `store=false` is not a guarantee of zero provider retention.

### 2. Generic OpenAI-compatible API

```dotenv
AI_PROVIDER=openai-compatible
COMPATIBLE_BASE_URL=https://YOUR_PROVIDER/v1
COMPATIBLE_MODEL=YOUR_MODEL_ID
COMPATIBLE_API_KEY=YOUR_PROVIDER_KEY
COMPATIBLE_JSON_MODE=json_schema
COMPATIBLE_TOKEN_FIELD=max_tokens
AI_TIMEOUT_SECONDS=110
```

The base URL includes the provider's API prefix (often `/v1`), not `/chat/completions`. The application appends that endpoint. Works with compatible hosted gateways or a local compatible server supporting Chat Completions, system/user messages and the configured token-limit parameter. This is not a guarantee of compatibility with every implementation. Leave `COMPATIBLE_API_KEY` blank for a trusted private keyless server. Use `max_completion_tokens` instead of `max_tokens` if the server requires it. Prefer `json_schema`; if the server supports only JSON-object mode set `COMPATIBLE_JSON_MODE=json_object`, or explicitly use `prompt` for a server that only produces JSON through instructions. The latter two do not constrain decoding to the schema upstream; every response is still validated locally and invalid results are rejected, with no silent fallback. API keys require HTTPS. HTTP is for a trusted private network only. Do not expose a keyless server to the Internet.

Responses are streamed by default (`AI_STREAM=1`), with the content accumulated and validated exactly as a non-streamed response. With streaming, `AI_TIMEOUT_SECONDS` is an inactivity timeout (maximum silence between chunks), so a slow local model does not trip the timeout while it is still producing output; a stalled connection is still caught after that interval. Set `AI_STREAM=0` to send a single non-streaming request governed by one total deadline, for a gateway that does not support streamed Chat Completions.

**Speculative decoding and quoted characters.** Some self-hosted servers (e.g. llama.cpp with `--spec-*` / draft-model speculative decoding) can split a multi-byte character — an em dash, curly quote, accented letter — across draft tokens and emit a Unicode replacement character (`�`) in its place. This is a model-server artifact, not a client decoding issue, and it has a quality-critical consequence: primary-text evidence is accepted only when the quoted anchor appears **verbatim** in the retrieved passage, so a mangled character inside a quoted span will cause an otherwise-valid assessment to be rejected (the user can retry, and decoding is nondeterministic so a retry often succeeds). If your sources contain such characters — the classical translations in the default corpus do — disable speculative decoding on the model server so quoted characters stay exact. Reasoning models are also verbose: the app allows AI-generated Socratic questions up to 800 characters, but lowering the model's reasoning effort keeps questions concise and assessments much faster.

### 3. Native Ollama (self-hosted)

```dotenv
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=YOUR_INSTALLED_MODEL_TAG
OLLAMA_API_KEY=
OLLAMA_NUM_CTX=65536
AI_TIMEOUT_SECONDS=600
```

Install and run Ollama on a machine with sufficient RAM/VRAM, pull a suitable model with `ollama pull YOUR_MODEL_TAG`, and confirm that it supports native JSON Schema structured output. Use `ollama list` to confirm the exact tag. Use a locally executed model, not an Ollama cloud model. The adapter sends a request to `/api/chat`, with the schema in `format`, context length and output budget in `options`, and reads `message.content`. By default it streams the response (NDJSON) so a slow local model does not trip `AI_TIMEOUT_SECONDS`, which with streaming is an inactivity timeout (silence between chunks), not a total deadline; set `AI_STREAM=0` for a single non-streaming request. No OpenAI account or key is required. With Docker Compose, `host.docker.internal` maps to the host gateway. On Linux the Ollama listener must be reachable from the Docker network; bind to a private reachable interface and firewall access to trusted clients only. If Ollama runs in a separate container on the same private Docker network, use its service hostname instead. When running `python server.py` directly on the same machine as Ollama, use `http://127.0.0.1:11434`. Do not publish port 11434 publicly. Optional bearer authentication for a reverse proxy requires HTTPS. `OLLAMA_NUM_CTX=65536` is a requested context size, not guaranteed model capability; tune for hardware and model, and verify that long review prompts are not truncated. Smaller models may fail to follow instructions or produce reliable philosophical analysis even if JSON is valid. Ollama is an external service and is not installed by the app's Compose file.

### Switching and verifying

1. Update `.env` for the chosen backend. The other backend credentials are ignored.
2. Run `docker compose run --rm --no-deps app python -m unittest -v test_workflow test_production test_providers test_static test_logging`.
3. Run `docker compose run --rm --no-deps app python smoke_live.py` and inspect the assessment against its sources. Check a guided case as well as an independent case in the browser, including both assessment calls and the citation checks. Run the evaluation harness for the actual chosen model (see below). Repeat these checks when changing model, endpoint or provider.
4. Run `docker compose up -d --force-recreate app` to apply the environment. Confirm About shows the intended backend and model. Monitor errors, latency and resource usage. The configurable AI timeout is 10–600 seconds per call; the supplied proxy and worker limits allow for the two-call assessment. Slow models may need a more capable host. No provider is selected on a per-visitor basis.

For direct local development, copy `.env.example` to `.env` and fill in the chosen backend. `server.py` loads `.env` automatically on startup. Docker Compose also loads it via `env_file`.

### Second-model review (optional)

Every assessment is produced by a draft call and then an independent review call. By default both use the primary backend. To reduce shared blind spots you may route the **review** through a *different* model: set `REVIEW_AI_PROVIDER` and the matching `REVIEW_`-prefixed keys in `.env` (same key names as the primary backend, with a `REVIEW_` prefix — e.g. a cloud model reviewing a local draft, or a second local model). The draft is always produced by the primary backend. If a configured reviewer is unreachable at request time, the review automatically degrades to the primary model and logs `review.degraded`, so availability is never tied to the reviewer. Leave `REVIEW_AI_PROVIDER` blank to have the primary model perform the review (the single-model default). The About screen shows whether a separate reviewer is configured.

### Evaluating a model's fidelity

`evaluate.py` runs a set of known cases (from `EVALUATION.md`) through the configured model and checks whether it *classifies* each case as a classical realist should — the status and whether an unjust inversion is identified. Fabrication guards (verbatim source anchors, known principle IDs, graph integrity) are already enforced inside every assessment, so this harness measures judgment, not citation validity. It is **billable** (two model calls per case) and is an operator tool, not part of the unit suite.

```
docker compose run --rm --no-deps app python evaluate.py        # all cases
docker compose run --rm --no-deps app python evaluate.py hidden-defect nation-unjust   # a subset
```

The exit code is 0 only when every case passes, so it can gate a release. A pass measures one model's judgment on known cases; it is not proof of correctness, and competent human review per `EVALUATION.md` still applies. Add or revise cases in `eval_cases.json` as the framework and corpus evolve.

API documentation consulted on 3 December 2026 (no publication date stated on the referenced API pages): [OpenAI Responses API migration guide](https://platform.openai.com/docs/guides/migrate-to-responses), [OpenAI Chat Completions reference](https://platform.openai.com/docs/api-reference/chat/create), [Ollama native chat API](https://docs.ollama.com/api/chat), [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs). These documents establish interface formats, not the tested compatibility or reasoning performance of any particular model.

## Logging
The application emits structured JSON logs (one object per line) to stderr, which Docker and gunicorn capture. Set `RIGHT_ORDER_LOG_FILE` to also write a rotating log file (2 MB × 3). Control verbosity with `RIGHT_ORDER_LOG_LEVEL` (`DEBUG`, `INFO` default, `WARNING`, `ERROR`). Each request is tagged with a correlation id that is also returned in the error response body, so an operator can match a user-reported error to its log line.

Logged events are operational only: server start, corpus download/ready, each AI call (stage, provider, model, latency, outcome), assessment status, rate-limit blocks, and request errors. Error-level AI and corpus events carry `actionable`, `suggestion` and `severity_reason` fields for automated triage. **Logs never contain case text, question answers, proposals, justifications, AI prompt inputs, AI response bodies, retrieved passage text, or raw IP addresses.** Client identifiers in logs are the same HMAC-hashed, non-reversible value used for quotas, truncated. `test_logging.py` includes a regression test that drives a full assessment with sentinel strings and asserts none reach the logs.

## Operations and launch checks
- The application has a per-IP and global daily request quota backed by SQLite, server-side API key, bounded inputs, same-origin POST checks, security headers, non-root container, TLS proxy, and no server-side case storage. Rate limits reserve calls before work; rejected requests can consume quota. IPs are HMAC-hashed for quotas. The proxy must be the sole public ingress and overwrite X-Real-IP. Use one deployment instance; the SQLite volume and signing secret must persist. For multiple replicas use a shared quota system. Add host-level DoS protection and monitor availability and spending. These controls are not a security audit. Restrict log access; infrastructure and the AI provider may keep metadata under their policies.
- The default limits are 150 daily requests/call reservations globally and 15 per IP, configurable. Independent questions also reserve one quota unit to limit abuse. Where applicable, set appropriate provider spending limits, monitor token use, and avoid using the same API key for other workloads. A public service carries recurring hosting and API costs.
- Source cache is built by `corpus.py`. Refresh with the same compose run command; a failed refresh retains a previous cached section. Source dates are displayed; no silent substitute for missing corpus. Five available sections are required at production startup, and three independent sections at assessment time. Prefer all intended sections available before launch. The operator can add more lawful text URLs to `sources.json`; do not add untrusted or private URLs. Cache is local to the persistent data volume, not included in the ZIP. Existing text passages are not sent to users in bulk. Check edition and rights, source completeness and absence of extraneous content. PDF extraction may omit some text; use an accessible text edition where feasible.
- Model output is validated against the same strict local schema on all three backends, then checked for source IDs, short exact quote anchors, graph integrity and status consistency. Source anchors verify that wording occurs in retrieved text, not that an inference is sound. Retrieval is lexical and can omit relevant texts; the independent critique is another AI call and can share mistakes. The AI reasons conditionally on user facts rather than verifying current-world claims. No guarantee of truth, safety, complete coverage or independence of the second model. Do not publish private cases; review exported text. Users can challenge the AI and bring the case to Discord; community review is voluntary.
- Run a real browser test on desktop and mobile, including a full live case with API credentials, a case with no inversion, a case with uncertain facts, source link/anchor inspection, changed circumstances, download, clipboard, and the actual Discord destination. Verify the app remains usable by keyboard and assistive technology; run an accessibility/security review before broad public release. `test_browser.py` provides repeatable automated browser checks: `pip install playwright && playwright install chromium && python -m unittest -v test_browser` in a development environment with normal loopback browser access.

## Local inspection (not public hosting)
Python 3.10+. Copy `.env.example` to `.env` and fill in your chosen backend credentials. Then:

- **Windows:** double-click `START-WINDOWS.bat`
- **macOS / Linux:** open a terminal in the project folder and run `bash start.sh`

Both launchers check that Python is installed, install any missing requirements automatically, and start the server. On first run the corpus is downloaded in the background — the browser opens immediately and AI becomes available once indexing finishes (watch the terminal). The worked example and independent reasoning work without credentials. The operator should not distribute API keys.

## Verification record
45 automated unit/integration tests pass: the original 20, 13 provider tests (including streamed and non-streamed transport), static front-end asset checks (JS parses, CSS classes defined), and logging tests including a privacy regression test that asserts no case text or identifiers reach the logs — all using mocked transport responses, payload checks and schema validation. Python and JavaScript syntax checked. Chromium launched, but navigation to the local application was blocked with ERR_BLOCKED_BY_ADMINISTRATOR; the three browser tests could not execute. Direct network access was blocked by DNS failure, so real source downloads and live calls to any of the three AI backends were not performed. Docker image build, external HTTPS, actual Discord channel and live philosophical results are unverified. The source registry is a curated starting collection, not a fully collected and audited corpus of the entire tradition. Some source URLs were checked through online search, others are configured candidates for the deployment preflight. There is no claim of official Guild certification or exhaustive review. See EVALUATION.md for philosophical evaluation criteria and examples. No account credentials or secrets are in this archive.

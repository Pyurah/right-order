# Right Order — Realist Guild

A mobile-friendly web application for learning and exercising classical realist practical reason.
A visitor describes a situation, works through five Socratic questions and a tailored challenge,
independently proposes and justifies an action, and then receives a structured AI-assisted assessment
grounded in primary texts from Aquinas, Aristotle, Cicero, Butler, Augustine, Reid and others.

The tool is a Socratic study aid, not a moral authority. It retrieves source passages, generates a
structured assessment, and has a second model call critique and revise it. The result states
uncertainty, reasons, source anchors, moral constraints, alternatives, a counterexample and changed
circumstances. The user can revise and repeat, print or export a discussion summary, and bring cases
to the Guild's Discord for voluntary community discussion.

---

> ## ⚠️ Important — read before installing
>
> Right Order is free, experimental, open-source software provided without warranty or any commitment
> to support, maintenance or continued development.
>
> You use the software **at your own risk**. You are responsible for all associated costs, including
> AI API charges, hosting fees and computing resources. No guarantees are made concerning
> philosophical accuracy, security, reliability or damage-free operation.
>
> Please read the [MIT License](LICENSE) and [Project Notice](NOTICE.md) before downloading,
> installing or using the software.

---

**Community:** Join the Realist Guild on Discord — [discord.gg/pRCx97ausk](https://discord.gg/pRCx97ausk)

---

## Contents

- [Quick start (local)](#quick-start-local)
- [Deploy (self-hosted)](#deploy-self-hosted)
- [AI configuration](#ai-configuration)
- [Logging](#logging)
- [Operations](#operations)
- [Testing](#testing)
- [Evaluation](#evaluation)
- [Philosophy and limitations](#philosophy-and-limitations)

---

## Quick start (local)

Python 3.10+ is required. There are two ways to get the files.

**Option 1 — Download ZIP (no git required)**

1. Go to [github.com/Pyurah/right-order](https://github.com/Pyurah/right-order)
2. Click the green **Code** button, then **Download ZIP**
3. Extract the ZIP to a folder of your choice
4. Open that folder and continue with the steps below

**Option 2 — Clone with git**

```bash
git clone https://github.com/Pyurah/right-order.git
cd right-order
```

**Running the application**

Copy `.env.example` to `.env` and fill in credentials for your chosen AI backend
(see [AI configuration](#ai-configuration) below), then:

- **Windows:** double-click `START-WINDOWS.bat`
- **macOS / Linux:** `bash start.sh`

Both launchers install missing dependencies and start the server. On first run the corpus downloads in
the background — the browser opens immediately and AI becomes available once indexing finishes (watch
the terminal). The worked example and independent reasoning mode work without credentials.

---

## Deploy (self-hosted)

Requires a Linux VPS or Docker-capable host with persistent storage, outbound HTTPS, ports 80/443, DNS
control, Docker Engine and Compose v2. The included Caddy proxy obtains TLS automatically once DNS
resolves and ports are reachable.

1. Clone the repo. Copy `.env.example` to `.env`. Fill in your hostname, HTTPS origin, chosen AI
   backend, Discord channel URL, and a random signing secret:
   ```
   python3 -c 'import secrets; print(secrets.token_hex(32))'
   ```
   Never commit `.env`.

2. Build the image:
   ```
   docker compose build app
   ```

3. Build the corpus (downloads and indexes the configured primary texts):
   ```
   docker compose run --rm --no-deps app python corpus.py
   ```
   The registry includes 31 source sections. Confirm each URL resolves to the intended text and that
   applicable rights and access terms permit indexing. Remove any entries you cannot lawfully process
   and rebuild. No full text is redistributed by this repository.

4. Run the test suite:
   ```
   docker compose run --rm --no-deps app python -m unittest -v test_workflow test_production test_providers test_static test_logging
   ```

5. Run the live smoke test (two billable model calls):
   ```
   docker compose run --rm --no-deps app python smoke_live.py
   ```
   Inspect the resulting citations and assessment. Set provider spending limits before this step.

6. Start and verify:
   ```
   docker compose up -d
   docker compose ps
   ```
   Check `https://YOUR_DOMAIN/healthz`, the home screen, and run a full browser test on desktop and
   mobile before distributing the URL. The application allows anonymous access; no user account or AI
   subscription is required.

---

## AI configuration

The operator selects `AI_PROVIDER` in `.env`; visitors never choose or see the backend. All three
providers use the same philosophical prompts, corpus retrieval, completion gates, draft/review workflow,
local schema validation, citation and graph integrity checks. There is no automatic failover. The About
screen shows the configured provider and model.

A working configuration is not proof of philosophical quality — qualify each model using the
[evaluation harness](#evaluation) and a live smoke test before public use.

### 1. Direct OpenAI

```dotenv
AI_PROVIDER=openai
OPENAI_API_KEY=YOUR_PROJECT_KEY
OPENAI_MODEL=gpt-5-mini
AI_TIMEOUT_SECONDS=110
```

Uses the Responses API with JSON Schema structured output and `store=false`. OpenAI billing is separate
from ChatGPT subscriptions.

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

Works with any hosted gateway or local server supporting Chat Completions, system/user messages and the
configured token-limit parameter. The base URL includes the provider's path prefix (often `/v1`); the
application appends `/chat/completions`. Leave `COMPATIBLE_API_KEY` blank for a trusted private
keyless server. Use `max_completion_tokens` instead of `max_tokens` if the server requires it.

Prefer `json_schema`; set `COMPATIBLE_JSON_MODE=json_object` for servers that support only JSON-object
mode, or `prompt` for servers that produce JSON only through instructions. The latter two do not
constrain decoding upstream — all responses are validated locally and invalid results are rejected with
no silent fallback.

Responses are streamed by default (`AI_STREAM=1`). With streaming, `AI_TIMEOUT_SECONDS` is an
inactivity timeout (maximum silence between chunks) rather than a total deadline. Set `AI_STREAM=0`
for a single non-streaming request if the gateway does not support streamed Chat Completions.

**Note on speculative decoding.** Some self-hosted servers (e.g. llama.cpp with draft-model speculative
decoding) can emit a Unicode replacement character (`�`) in place of a multi-byte character split
across tokens. Because quote anchors must appear verbatim in retrieved text, a mangled character inside
a quoted span will cause an otherwise-valid assessment to be rejected. If your corpus contains em
dashes, curly quotes or accented letters (the default classical translations do), disable speculative
decoding on the model server.

### 3. Native Ollama (self-hosted)

```dotenv
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=YOUR_INSTALLED_MODEL_TAG
OLLAMA_API_KEY=
OLLAMA_NUM_CTX=65536
AI_TIMEOUT_SECONDS=600
```

Install and run [Ollama](https://ollama.com) on a machine with sufficient RAM/VRAM, pull a model with
`ollama pull YOUR_MODEL_TAG`, and confirm it supports native JSON Schema structured output. Use
`ollama list` to confirm the exact tag. No OpenAI account or key is required.

With Docker Compose, `host.docker.internal` resolves to the host gateway. On Linux the Ollama listener
must be reachable from the Docker network; bind to a private interface and firewall to trusted clients
only. Do not publish port 11434 publicly. `OLLAMA_NUM_CTX=65536` is a requested context size — tune
for your hardware and verify that long review prompts are not truncated. Smaller models may produce
valid JSON but unreliable philosophical analysis.

### Second-model review (optional)

Every assessment uses a draft call followed by an independent review call. Both default to the primary
backend. To route the review through a different model, set `REVIEW_AI_PROVIDER` and the matching
`REVIEW_`-prefixed keys in `.env` (same names as the primary backend). If the reviewer is unreachable
at request time it degrades automatically to the primary model and logs `review.degraded`. Leave
`REVIEW_AI_PROVIDER` blank to use the primary model for both.

### Switching backends

1. Update `.env`. Unused credentials are ignored.
2. Run the test suite (step 4 above).
3. Run `smoke_live.py` and inspect the assessment.
4. `docker compose up -d --force-recreate app` to apply the change.
5. Confirm the About screen shows the intended backend and model.

---

## Logging

Structured JSON logs (one object per line) are emitted to stderr, captured by Docker and gunicorn.

- Set `RIGHT_ORDER_LOG_FILE` to also write a rotating log file (2 MB × 3).
- Control verbosity with `RIGHT_ORDER_LOG_LEVEL` (`DEBUG`, `INFO` default, `WARNING`, `ERROR`).
- Each request carries a correlation ID returned in error responses, so a user-reported error can be
  matched to its log line.

Logged events cover server start, corpus status, each AI call (stage, provider, model, latency,
outcome), assessment status, rate-limit blocks and request errors. Error-level events include
`actionable`, `suggestion` and `severity_reason` fields for automated triage.

**Privacy:** logs never contain case text, question answers, proposals, justifications, AI prompt or
response content, retrieved passages or raw IP addresses. Client identifiers are HMAC-hashed and
truncated. A regression test in `test_logging.py` asserts that sentinel strings do not reach the logs.

---

## Operations

- **Rate limits:** 150 daily AI calls globally and 15 per IP by default, configurable via
  `RIGHT_ORDER_DAILY_AI_REQUESTS` and `RIGHT_ORDER_PER_IP_DAILY`. Limits are backed by SQLite and
  reserve quota before work begins. Set provider spending limits in addition to these.
- **Quota storage:** the SQLite database and signing secret must persist across container restarts
  (use a named volume). For multiple replicas, use a shared quota backend.
- **Corpus:** built by `corpus.py` and cached in the persistent data volume. Refresh by re-running
  `corpus.py`; a failed refresh retains the previous cache. Five available sections are required at
  production startup; three are required at assessment time.
- **Security:** same-origin POST checks, security headers, non-root container user, TLS proxy. The
  Caddy proxy must be the sole public ingress and must overwrite `X-Real-IP`. Add host-level DoS
  protection. These controls are not a substitute for a full security review.
- **Model output validation:** all responses are validated against a strict local schema, then checked
  for real source IDs, verbatim 3–12 word quote anchors in retrieved text, graph integrity and status
  consistency. Source anchors confirm wording appears in retrieved text, not that an inference is sound.

---

## Testing

```bash
# Full suite (mocked AI transport — no API calls, no cost)
python -m unittest -v test_workflow test_production test_providers test_static test_logging

# Browser tests (requires Playwright and a running local server)
pip install playwright && playwright install chromium
python -m unittest -v test_browser

# Live smoke test (two billable model calls)
python smoke_live.py
```

45 automated tests cover server logic, WSGI/rate limiting, all three AI transports (streamed and
non-streamed), static asset integrity, and a privacy regression that asserts no case text reaches
the logs.

---

## Evaluation

`evaluate.py` runs known cases through the configured model and checks whether it classifies each one
as a classical realist should — the status and whether an unjust inversion is identified. This measures
judgment, not citation validity (fabrication guards are enforced inside every assessment).

```bash
docker compose run --rm --no-deps app python evaluate.py               # all cases
docker compose run --rm --no-deps app python evaluate.py hidden-defect # a subset
```

This is billable (two model calls per case). Exit code 0 means every case passed. See `EVALUATION.md`
for the cases, expected reasoning features and scoring criteria for human review. A passing score
measures one model's judgment on known cases; it is not a guarantee of correctness.

---

## Philosophy and limitations

- The tool applies the Realist Guild's editorial classical realist framework. It is not a universally
  agreed philosophical canon, an officially approved curriculum or a claim of unanimous historical
  agreement.
- Assessment output is conditional on user-supplied facts. The AI does not verify claims independently.
  Source anchors confirm that quoted wording appears in retrieved text — not that an inference is
  philosophically sound.
- Retrieval is lexical and may omit relevant texts. The independent review is a second AI call and can
  share the same blind spots.
- The tool is a Socratic study aid. It has no virtue, no conscience and no authority to command a
  person's moral judgment.
- Community agreement does not establish truth. Users are encouraged to bring cases to the
  [Realist Guild Discord](https://discord.gg/pRCx97ausk) for voluntary human discussion and correction.
- In urgent safety, medical, legal or crisis cases the application provides general educational context
  and directs users to qualified assistance.

---

## Acknowledgements

Primary texts retrieved from [New Advent](https://www.newadvent.org),
[Internet Classics Archive](https://classics.mit.edu),
[Project Gutenberg](https://www.gutenberg.org),
[CCEL](https://ccel.org),
[Early Modern Texts](https://earlymoderntexts.com) and the
[Vatican website](https://www.vatican.va). The modernized Reid edition is by Jonathan Bennett and is
explicitly identified in the application. No full text is redistributed by this repository.

---

## Licence

Released under the [MIT License](LICENSE). Copyright (c) 2026 Realist Guild.
See [NOTICE.md](NOTICE.md) for full project policies and disclaimers.

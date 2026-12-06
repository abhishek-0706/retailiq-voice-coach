# RetailIQ Voice Coach

**Team EvolveX - Abhishek Agarwal and Faizan Hussain Khan**
Build with Google Gemini Hackathon / Customer & Frontline Voice Agents

One approved product flyer becomes a source-grounded regional-language practice session and an in-store voice assistant.

[Try the working prototype](https://retailiq-voice-coach-zcnfunoaha-el.a.run.app) | [Watch the demo](https://retailiq-voice-coach-zcnfunoaha-el.a.run.app/demo.html) | [Submitted prototype deck](docs/submission/EvolveX_RetailIQ_Prototype_Deck.pdf)


## What the prototype does

1. Upload a PDF, PNG or JPEG flyer (up to 5 MB), or use one of three fictional sample products.
2. Gemini extracts product facts with exact source quotes and page references. A trainer reviews, edits and approves them.
3. **Sales practice:** Gemini Live plays a hurried or price-conscious customer. The associate practises aloud, interrupts and handles objections.
4. **Frontline assist:** Gemini retrieves approved flyer evidence and answers product questions. For missing information it can create a clarification draft through a backend tool. The associate explicitly confirms it before manager handoff.
5. After practice, Gemini reviews associate claims against the **fact-pack snapshot used in that session**, identifies unsupported promises and suggests a retry.
6. Track attempts by associate, product and language; export readiness CSV, integration JSON or an xAPI statement for an LMS/CRM adapter.

English, Hindi and Tamil are the initial pilot languages. Telugu, Marathi, Bengali and Kannada are exposed as beta options. The instruction supports natural Hinglish/Tanglish switching while retaining product names, numbers and offer conditions.

This is a working prototype, not a validated production rollout. Sample product flyers are fictional. AI-generated facts and coaching require human review.

## Google Cloud deployment

The hosted app uses Cloud Run, Cloud Storage, and Gemini through Vertex AI in `evolvex-retailiq-20261206`. The Cloud Run service account authenticates model requests using Application Default Credentials; the deployed service needs no Gemini API key. Flyer extraction uses Gemini 4 Argon. Coach feedback uses Gemini 3.8 Flash with LOW reasoning and structured JSON on the global endpoint. All approved facts and conversation turns remain in the grading context. [The paired model check](docs/validation/feedback-model-comparison.json) covers three synthetic cases per model: Flash took 2.469-4.746 seconds, compared with 7.783-86.723 seconds for Argon LOW. Both passed the scoped checks; this small sample is not a latency guarantee. Gemini 4 Neon returned an account-eligibility restriction during checks. Voice uses the available Vertex-native Gemini 3.8 Live model in `us-central1`, with the Aoede stock voice and default reasoning settings. Gemini 4 Live was not available on this project's Vertex endpoints during migration checks.

All new hosted inference is routed to that project and its linked billing account. The team confirmed the hackathon coupon was redeemed into that account; promotional eligibility, remaining balance and expiry remain governed by the coupon and Google Cloud Billing. Scale-to-zero, one maximum instance and 90-second voice sessions bound the demo footprint. Budgets are alerts, not hard spending caps.

## Run locally

Python 3.13+ is recommended. Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# Set GEMINI_API_KEY in .env. Never commit it.
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8080
```

Open http://localhost:8080 in Chrome or Edge. Allow the microphone and use headphones. Hosted microphone access requires HTTPS. `run.ps1` is a convenience launcher.

Without an API key you can inspect the interface, sample facts, source PDFs and economics scenario. Extraction, real-time voice and feedback require either a configured local key or Vertex AI project access through ADC. Errors do not silently fall back to canned AI responses.

Defaults are configurable in `.env`. The shipped values are for **local development against an AI Studio API key**: `FACTS_MODEL=gemini-3.5-flash-lite`, `FEEDBACK_MODEL=gemini-3.5-flash-lite`, `LIVE_MODEL=gemini-4-live`, `LIVE_VOICE=Fola`, `MAX_SESSION_SECONDS=90`. The **hosted Cloud Run deployment described above runs a different set** — `FACTS_MODEL=gemini-4-argon`, `FEEDBACK_MODEL=gemini-3.8-flash`, `LIVE_MODEL=gemini-3.8-live`, `LIVE_VOICE=Aoede` — because those are the models available to this project through Vertex AI. Model availability differs by account and endpoint, so confirm yours with `python -m tools.list_models` and `python -m tools.probe_live English` rather than assuming either set works.

## Demonstration

The current video has an Indian-English introduction and closing, Hindi practice and Bengali assistance. The 4 minute 10 second video was recorded on the Vertex deployment before the feedback optimization: it uses Argon for extraction and feedback, plus Gemini 3.8 Live for voice. The current app uses Flash for feedback. The video preserves live response waits; extraction and feedback-processing waits are shortened. [Production notes](docs/demo/Video_v4_Production_Notes.json).


[Download the recording script (Word)](docs/submission/RetailIQ_EvolveX_Final_Recording_Script.docx) | [Copy-ready script text](docs/submission/RetailIQ_EvolveX_Final_Recording_Script.txt)


- Review a sample flyer and approve the facts.
- Choose Tamil or Hindi, enter an associate training ID, and select **Sales practice**.
- Make a short pitch; interrupt the customer once. Include one unsupported promise, such as an unstated country-of-origin claim, to test grounded feedback.
- End the session and inspect claim-level citations, retry focus and readiness exports.
- Select **Frontline assist**. Ask the price, then ask for the product's country of origin. Ask to raise a clarification and confirm when prompted.
- Confirm the resulting draft in the manager queue. A manager must enter a response to resolve it.
- Open Pilot insights to inspect cost assumptions and learner-specific attempts.

## Architecture

```mermaid
flowchart LR
    A[Associate browser: mic, speaker, transcript] <-->|same-origin WebSocket| B[FastAPI relay]
    B <-->|native audio + transcription + tools| C[Gemini Live]
    D[Approved flyer] --> E[Gemini structured fact extraction]
    E --> F[Trainer review and approval]
    F --> G[Versioned product fact pack]
    G --> B
    C --> H[Retrieve product evidence]
    H --> G
    C --> I[Create clarification draft]
    I --> J[Associate confirms handoff]
    J --> K[Manager queue / demo CRM adapter]
    B --> L[Session transcript + source snapshot]
    L --> M[Gemini grounded feedback]
    M --> N[Readiness history / CSV / JSON / xAPI]
```

The hosted app authenticates through its Cloud Run service account and has no Gemini API key mapping. Optional local Developer API credentials stay on the server. Fact packs, session records and tickets use an atomic JSON store for this single-instance prototype. `RETAILIQ_DATA_DIR` selects a persistent writable directory. Sample drafts seed on first start without importing previous conversations or approvals.

## Addressing shortlist feedback

### Noisy-store testing

The browser enables echo cancellation and noise suppression. Push-to-talk works with Space or a touch button. Test records distinguish quiet, simulated-noise and real-store sessions. Interrupted model audio is cleared immediately.

`tools/noise_benchmark.py` mixes a consented 16kHz mono PCM speech recording with background noise at controlled 20/10/0 dB SNR. It can replay each clip through the real Gemini Live API and report transcript word error rate, first response delay and output-audio bytes.

```powershell
python -m tools.noise_benchmark --speech speech.wav --noise store-noise.wav --reference expected.txt --language Tamil --live
```

Omit `--noise` to use deterministic synthetic noise. Those results are labelled **synthetic noise**, not real-store evidence. Recordings and generated audio stay in ignored `artifacts/`. See [field-test protocol](docs/FIELD_TEST_PROTOCOL.md). A public-domain recorded-supermarket ambience clip and a synthetic Hinglish associate fixture are bundled in [examples/audio](examples/audio) for reproducible store-noise replay.

The main browser latency reports push-to-talk release to scheduled browser audio playback when PTT is used. In automatic mode, it reports an estimate from the last detected microphone activity to scheduled playback; store noise can make that estimate unavailable or unreliable. This includes VAD/network/relay/model/playback scheduling but does not measure the physical speaker onset. Client-reported samples and their method are saved per session. The separate server transcript-fragment-to-first-audio timing is retained only as a diagnostic proxy, clearly labelled. No sub-second or percentile performance guarantee is claimed.

### Per-session unit economics

[The cost model](docs/UNIT_ECONOMICS.md) separates explicit planning assumptions from measured transport duration and feedback-token usage. Unknown model rates show no dollar estimate. No completed sessions means no measured average.

### LMS/CRM readiness and actions

`GET /api/readiness` and `/api/readiness.csv` track attempts per associate/product/language. `GET /api/integrations/{session_id}` produces a stable event payload; `/xapi` produces an LMS xAPI statement. These exports do not automatically write to a third-party LMS.

The voice tool `raise_clarification_ticket` writes a persistent record to the demo CRM adapter. Draft -> associate confirmation -> manager response is visible in the app. This is an actual local backend action; no external CRM account is claimed. Completion is not certification: readiness remains `trainer_review_required`.

## Validation

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
# With the local server running:
python -m tools.browser_check
# These make real Gemini calls:
python -m tools.live_flow_check
python -m tools.probe_live Tamil
```

The current regression suite has 69 tests. Feedback checks cover concurrent-request coalescing, complete context preservation, supported model settings and date-sensitive pricing. Browser checks verified the elapsed waiting timer, cached feedback message and error recovery. The post-submission [code-quality review](docs/validation/code-quality-review.json) covers product-response races, SDK cleanup, voice cancellation, CSV export safety, unknown model prices and chronological readiness. Runtime dependency audit: 35 resolved packages, no known vulnerabilities reported at review time. CI enforces correctness lint, dependency consistency and regression tests. The submitted deck and video remain their recorded snapshots. Only `tests/` is collected by pytest; live API probe scripts do not run by accident. Test results and live-check evidence are in [docs/validation](docs/validation). Synthetic inputs are labelled.

## Deploy

The Dockerfile runs the same app on `$PORT`. Google Cloud deployment instructions are in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). Use the runtime service account for hosted Vertex AI; use Secret Manager only for optional external API credentials. Mount durable storage and use a single instance for the file-store prototype. Production would need authenticated roles, a shared transactional store and a tenant-aware integration service.

Gemini Enterprise agent registration and a live third-party LMS/CRM connection are not claimed as deployed capabilities. The hosted prototype uses Gemini through Vertex AI and a local CRM adapter. Local API-key development remains optional.

## Team and provenance

Faizan Hussain Khan created the initial voice-coaching application supplied for this build. The finals iteration adds upload and fact editing, source snapshots, voice retrieval/actions and human handoff, test evidence, explicit economics and readiness exports. Abhishek Agarwal and Faizan Hussain Khan submit as **Team EvolveX**.

No API keys, Cloud-credit coupons, virtual environments, prior private sessions or customer recordings belong in this repository.

## References

- [Gemini Live API](https://aistudio.google.com/docs/live-api)
- [Live capabilities: transcription, interruption and language support](https://aistudio.google.com/docs/live-api/capabilities)
- [Gemini API pricing](https://aistudio.google.com/docs/pricing)
- [ADL xAPI specification](https://github.com/adlnet/xAPI-Spec)

## AI evaluation and public-demo safeguards

A versioned 30-case synthetic English/Hindi/Bengali corpus now tests quantities, pricing, allergy and return-policy contradictions, unknown details, customer-role separation and prompt-injection attempts. The live [evaluation report](docs/validation/feedback-evaluation-results.json) passed 30/30 reference/status checks. These cases are author-labelled and still await independent human review; this is not a general accuracy or field-validation claim.

The harness reports reference/label precision, recall, F1, unknown-claim detection, critical safety misses, per-language pass counts and feedback-generation p50/p95. At concurrency 3 the observed p50 was 5.854 s, p95 17.207 s and maximum 42.411 s over 30 calls. These are exploratory feedback timings, separate from the recorded voice measurements. CI replays the saved live outputs and fails on quality thresholds, critical misses, missing/duplicate cases, invalid citations, or changed dataset/prompt/generation settings. It also requires the report model to match the documented hosted model. Fresh live calls remain an explicit paid opt-in.

Commands and limitations: [evaluation instructions](examples/evaluation/README.txt). A strict human-review gate is available and currently blocks because independent review is pending.

Judge access stays public. Same-origin checks protect browser mutations and WebSockets; process-local quotas allow 20 paid request attempts per client address/hour, 60 total/hour and 8 extractions/hour. HTTP quota responses include Retry-After. Limits are configurable via RETAILIQ_PAID_REQUESTS_PER_CLIENT, RETAILIQ_PAID_REQUESTS_PER_HOUR and RETAILIQ_EXTRACTIONS_PER_HOUR. Quotas reset on a process restart and are not durable per-user limits or a billing cap. A proxy may share a client address.

Structured request logs contain a generated request ID, endpoint category, status and elapsed time; request bodies, query strings and raw client addresses are excluded. This adds correlation and request monitoring, not full distributed tracing or automated drift detection. Authenticated roles, tenant isolation, durable quotas, fluent human review and real-store evaluation remain deployment/pilot requirements. The submitted PDF and video are unchanged.

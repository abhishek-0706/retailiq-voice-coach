# Unit economics

The hosted app uses Vertex AI. Rates verified on 6 December 2026 against https://cloud.google.com/vertex-ai/generative-ai/pricing . Estimates use published paid-tier rates even when a test falls within a free allowance.

| Component | Assumption | Estimated USD |
| --- | --- | ---: |
| Gemini 3.8 Live audio input | 90 seconds at $0.005/min | 0.007500 |
| Gemini 3.8 Live audio output | 45 seconds at $0.018/min | 0.013500 |
| Live text context | 2,000 input tokens at $0.75/M | 0.001500 |
| Live text output | 300 tokens at $4.50/M | 0.001350 |
| Gemini 3.8 Flash feedback input | 2,500 tokens at $0.75/M | 0.001875 |
| Gemini 3.8 Flash feedback output | 600 tokens at $3.75/M | 0.002250 |
| Flyer ingestion, amortized | 2,000 input + 1,000 output tokens / 50 practices | 0.000560 |
| **Planning total / practice** | **Not measured spend** | **0.028535** |

At these assumptions, 1,000 practices have an estimated model cost of **$28.54**. The one-time flyer extraction is $0.0280. This excludes hosting, storage, taxes, retries, additional context reprocessing, Enterprise licences and LMS/CRM charges. More customer audio or repeated context increases cost. Do not present this as a billing invoice or a validated production cost.

Per-session rows use the rate schedule current when the report is viewed, not historical invoice reconciliation. Per-session rows use observed input/output PCM duration plus reported feedback token usage. These are deliberately labelled partial estimates because Live text/context accounting and ingestion are excluded. Live metadata is retained for later billing reconciliation; zero does not mean free when usage was not returned.

## Business case to validate

Measure manager minutes spent explaining each product, associate preparation time, supported claims and successful escalation of unknown policies. A transparent customer ROI worksheet is:

`net value = training minutes saved / 60 * loaded hourly cost - model usage - hosting - integration and review effort`.

Time savings and conversion uplift have not been established. Compare the same product task with manual flyer study, record the baseline, and have fluent reviewers score claims and language quality before publishing a benefit claim.

The planning worksheet conservatively rounds audio input from 25 tokens/second at $3/M ($0.0045/minute) up to $0.005/minute. Per-session Gemini 3.8 Live audio estimates use $0.0045/minute input and $0.018/minute output. Repeated session context and transcription are billed separately and excluded from the duration-only component.

The hosted configuration uses Gemini 4 Argon for extraction and Gemini 3.8 Flash LOW for feedback. Flash global introductory prices are $0.75/M input and $3.75/M output through 31 December 2026; from 1 January 2027 they become $1.50/M and $7.50/M. At the same assumptions the January total becomes $0.032660 per practice. The application selects the rate by date. Argon uses December 2026 standard global rates. Local Developer API defaults retain the Flash-Lite example; the app recomputes the worksheet from its configured text models. Published rates do not establish remaining promotional-credit balance.

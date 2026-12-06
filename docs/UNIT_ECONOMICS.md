# Unit economics

Rates verified on 6 December 2026 against https://aistudio.google.com/docs/pricing . Estimates use published paid-tier rates even when a test falls within a free allowance.

| Component | Assumption | Estimated USD |
| --- | --- | ---: |
| Gemini 4 Live audio input | 90 seconds at $0.005/min | 0.007500 |
| Gemini 4 Live audio output | 45 seconds at $0.018/min | 0.013500 |
| Live text context | 2,000 input tokens at $0.75/M | 0.001500 |
| Live text output | 300 tokens at $4.50/M | 0.001350 |
| Flash-Lite feedback input | 2,500 tokens at $0.30/M | 0.000750 |
| Flash-Lite feedback output | 600 tokens at $2.50/M | 0.001500 |
| Flyer ingestion, amortized | 2,000 input + 1,000 output tokens / 50 practices | 0.000062 |
| **Planning total / practice** | **Not measured spend** | **0.026162** |

At these assumptions, 1,000 practices have an estimated model cost of **$26.16**. The one-time flyer extraction is $0.0031. This excludes hosting, storage, taxes, retries, additional context reprocessing, Enterprise licences and LMS/CRM charges. More customer audio or repeated context increases cost. Do not present this as a billing invoice or a validated production cost.

Per-session rows use observed input/output PCM duration plus reported feedback token usage. These are deliberately labelled partial estimates because Live text/context accounting and ingestion are excluded. Live metadata is retained for later billing reconciliation; zero does not mean free when usage was not returned.

## Business case to validate

Measure manager minutes spent explaining each product, associate preparation time, supported claims and successful escalation of unknown policies. A transparent customer ROI worksheet is:

`net value = training minutes saved / 60 * loaded hourly cost - model usage - hosting - integration and review effort`.

Time savings and conversion uplift have not been established. Compare the same product task with manual flyer study, record the baseline, and have fluent reviewers score claims and language quality before publishing a benefit claim.

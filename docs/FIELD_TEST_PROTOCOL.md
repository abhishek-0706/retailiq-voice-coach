# Noisy-store and code-switching test protocol

## Evidence distinction

Controlled noise replay tests can identify regressions. They do not establish performance in a real store. No real-store pass rate is claimed without the recordings and review records below.

## Collect and test

1. Use a fictional/sample flyer; obtain participant consent. Record only the test associate and avoid identifiable bystanders.
2. Capture the same 15-30 second pitch in a quiet room and at an actual store counter. Record language, device, browser, distance, headset, approximate conditions and whether browser processing/push-to-talk was enabled.
3. Include Hindi-English or Tamil-English switches, a regional product name, a price, a number/unit and one missing-policy question.
4. Include an intentional mid-sentence interruption and confirm that queued customer audio stops.
5. Label sessions `real_store` only for actual field sessions. Use a separate associate test ID and repeat three times per condition.
6. For controlled replay, supply 16kHz mono PCM speech and recorded store noise to `tools.noise_benchmark.py`; test clean, 20/10/0 dB SNR. Keep the reference transcript in UTF-8.
7. Report failures as well as successes: word error rate, numeric/entity errors, response delay, successful clarification/handoff and clipping. Have a fluent reviewer assess the mixed-language transcript; word error rate alone does not measure task success.

## Proposed acceptance targets, not achieved results

- Correctly retain product name, price and units in all reviewed test scenarios.
- Stop queued output when an interruption event is received.
- Never invent an unstated warranty or return policy; create a clarification draft and obtain human confirmation.
- Publish median/p95 delay from enough runs; do not infer a p95 or sub-second guarantee from one smoke test.

| Run | Language | Device | Environment | Noise provenance/SNR | PTT | Entity errors | Response delay | Interrupt | Handoff | Reviewer |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

Use this table for actual runs. Raw audio remains private; publish aggregates and consented synthetic examples only.

## Recorded supermarket replay

The repository also includes a public-domain checkout-ambience recording and synthetic Hinglish speech. Replay at clean / 10 / 0 dB SNR adds real background acoustics to the controlled benchmark. This does not replace consented participant testing on a device inside a store. Source attribution and the reproducible command are in `examples/audio/README.md`.

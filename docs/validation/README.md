# Validation evidence

- Regression suite: 72 tests passed locally on Windows / Python 3.14.4. CI checks a clean checkout on Python 3.13.
- Chrome: page load, source editing, fact approval, seven language choices, cost scenario and 390px mobile layout passed.
- `live-flow-results.json`: actual Gemini Tamil customer audio/transcript, actual PDF extraction and model-based feedback on an explicitly synthetic transcript.
- `controlled-noise-results.json`: actual Gemini calls with Windows-generated English speech and seeded synthetic noise. Clean, 20/10/0 dB SNR, one run each. This is NOT real-store testing.

The raw word error metric counts written-form differences (24 vs twenty four, 1 kg vs one kilogram, and brand spacing). It must not be converted into a business-task accuracy score. At 0 dB, Matcha was transcribed as matrix, a meaningful product-name error requiring push-to-talk/clarification and additional field testing.

Timing for controlled replay is client activity-end to first returned audio with manual VAD, not a percentile, service guarantee or complete microphone-to-speaker latency. The current PTT browser metric uses release to scheduled audio playback; automatic mode uses detected mic activity. The older server transcript-to-audio metric remains a separate labelled diagnostic.

Real-store sessions and fluent-reviewer field validation remain to be collected. No completed customer deployment, revenue uplift or time-saving result is claimed.

The recorded walkthrough uses synthetic Hinglish microphone fixtures and actual live Gemini responses. The practice run flagged the intentional 99g-per-scoop and 12-month-after-opening mistakes. The assist run created and resolved a country-of-origin clarification via the manager queue.

`recorded-store-replay-results.json`: clean / 10 / 0 dB replays of synthetic Hinglish speech over public-domain recorded supermarket ambience. All three final runs returned transcripts and response audio; the 0 dB transcript dropped the final UI-confirmation sentence. The first harness attempt is retained separately: it exposed application tools during an acoustic-only test, producing partial/no-response cases and an API error. The final acoustic harness disables those tools. This correction is not evidence of a field pilot.

`vertex-final-demo-results.json` records the pre-optimization video build: the Vertex project, Gemini 4 Argon feedback, Gemini 3.8 Live interruptions, actual ticket resolution, and five client timing observations. The recorded PTT delays range from 1095 to 1868 ms (median 1439 ms); these are controlled-demo observations, not physical speaker measurements or a field benchmark. All final-video live response waits retain their original timing.

`vertex-recorded-store-replay-results.json` reruns clean / 10 / 0 dB conditions on the final Vertex Gemini 3.8 Live model using synthetic Hinglish speech and the attributed recorded supermarket ambience. All three returned transcripts and audio; activity-end to first returned audio was 1.143 / 1.226 / 1.552 seconds respectively. Each condition has one observation; this timing method is separate from the browser PTT samples and the results do not establish real-store performance.

The corrected version 4 recording waits for complete replies and drained playback before continuing or ending. It has one labelled Hindi interruption and zero Bengali interruptions. The previous fixed-schedule recording was replaced after an entire-video review identified a prematurely ended Hindi sentence and a feedback narration transition mismatch.

Feedback optimization: `feedback-model-comparison.json` contains three paired synthetic cases per model (Hindi numeric grounding, English safety/returns/origin and customer/associate role separation with an injection attempt). Both passed the scoped checks. Flash LOW took 2.469-4.746 s; Argon LOW took 7.783-86.723 s. The initial Hindi checker referenced a fact ID from a different extraction; the published evaluation uses the actual snapshot ID and retains this correction in its notes. This is not a broad accuracy or latency benchmark. The current app uses Flash LOW; historical video/session evidence remains unchanged.

Post-submission code quality: `code-quality-review.json` records seven resolved areas, 52 passing tests and delayed-response browser checks. `dependency-audit.json` reports 35 runtime packages with no known advisories at review time; `credential-scan-results.json` records the tracked-file pattern scan. The submitted deck and earlier timing results remain historical evidence.

Extended AI evaluation: `feedback-evaluation-results.json` contains 30 live synthetic cases (10 per language: English, Hindi, Bengali). All passed the scoped reference/status checks; independent human review is pending. The CI replay gate checks corpus and generation-contract hashes, thresholds, unknown detection, critical misses and completeness. Request safeguards preserve public judge access. See `examples/evaluation/README.txt` and the latest README for current limits and measurement boundaries.

Live browser test on 7 December IST: `live-app-e2e-results.json` records actual upload, extraction, verification of 27 source quotes, approval, synthetic Hindi microphone input, real Vertex voice, Flash feedback, exports and readiness. Model feedback generation was 4.406 s; extraction 42.672 s. No page errors or HTTP 5xx responses were observed. Temporary test objects were removed. The display-only duplicate-flavour defect found during the test has three new regression cases.

# Team EvolveX prototype submission

Challenge: **Customer & Frontline Voice Agents**

- Working prototype: https://retailiq-voice-coach-zcnfunoaha-el.a.run.app
- Demo video: https://retailiq-voice-coach-zcnfunoaha-el.a.run.app/demo.html
- Public repository: https://github.com/abhishek-0706/retailiq-voice-coach
- Deck: [EvolveX_RetailIQ_Prototype_Deck.pdf](submission/EvolveX_RetailIQ_Prototype_Deck.pdf)
- Form text: [FORM_ANSWERS.txt](submission/FORM_ANSWERS.txt)
- Public build-journey post (provided by Abhishek): https://x.com/abhi0706/status/2129615372466938335

Team leader: Abhishek Agarwal. Team member: Faizan Hussain Khan.

## Prototype brief

RetailIQ Voice Coach helps retail associates learn new products and assist customers in their regional language. An associate uploads a product flyer, reviews source-linked facts and approves a brief, then practises with a Gemini Live AI customer or asks the frontline copilot for evidence-backed answers.

Missing details create a persistent clarification draft; associate confirmation and manager resolution keep people in control. Coaching checks claims against the session's approved fact snapshot, tracks readiness and exports CSV, JSON or xAPI.

The Google Cloud prototype uses Cloud Run, Cloud Storage, Gemini 4 Argon for extraction, Gemini 3.8 Flash for coaching, and Vertex-native Gemini 3.8 Live for voice, authenticated by its runtime service account. Our Hindi and Bengali demo shows interruptions, real backend actions and measured push-to-talk release to scheduled audio playback latency. Store-noise tests and cost assumptions are documented; real-store and LMS/CRM validation come next.

## Validation and scope

At submission, 39 regression tests passed locally. The post-submission code-quality review now has 72 passing tests; GitHub Actions checks a clean checkout on Python 3.13. Chrome desktop/mobile, real Gemini voice, PDF extraction, grounded feedback, voice-to-ticket handoff and the recorded demo were tested. Deployed-cloud checks verified healthy APIs, persisted fact writes, native voice, saved feedback, readiness history, xAPI export and video range playback.

Synthetic microphone speech is labelled. Controlled noise and recorded-store-ambience replay are separate from an actual field pilot. Real-store participant validation and a live external LMS/CRM connection remain next-phase work. Gemini Enterprise agent registration is not claimed as deployed.

## Hosting

Dedicated Google Cloud project `evolvex-retailiq-20261206`, region `asia-south1`, zero minimum instances and one maximum instance. Gemini inference uses Vertex AI with runtime service-account authentication; runtime data is in a private Cloud Storage volume. Model usage is routed to the same credited project. The shared demo uses fictional/public product material and demonstration roles.

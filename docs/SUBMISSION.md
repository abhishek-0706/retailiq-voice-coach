# Team EvolveX prototype submission

Challenge: **Customer & Frontline Voice Agents**

- Working prototype: https://retailiq-voice-coach-zcnfunoaha-el.a.run.app
- Demo video: https://retailiq-voice-coach-zcnfunoaha-el.a.run.app/demo.html
- Public repository: https://github.com/abhishek-0706/retailiq-voice-coach
- Deck: [EvolveX_RetailIQ_Prototype_Deck.pdf](submission/EvolveX_RetailIQ_Prototype_Deck.pdf)
- Form text: [FORM_ANSWERS.txt](submission/FORM_ANSWERS.txt)
- Public build-journey post: **Add the team's actual public social-post URL. No post has been published by this tool.**

Team leader: Abhishek Agarwal. Team member: Faizan Hussain Khan.

## Prototype brief

RetailIQ Voice Coach helps retail associates prepare for launches and answer live customer questions in regional languages. Upload an approved flyer, review source-linked facts, then practise with a native-voice Gemini customer or switch to frontline-assist mode. The copilot retrieves flyer evidence and, for missing product details, creates a clarification draft through a backend tool. Associate confirmation and a manager response keep people in control. Post-practice feedback checks claims against the original approved fact pack and records learner-specific readiness, with CSV/JSON/xAPI exports. The prototype includes Hinglish/Tanglish instructions, interruption handling, visible diagnostic latency, controlled-noise replay tests and explicit per-session cost assumptions. Fictional sample flyers and a labelled synthetic-microphone demo make it reproducible. Real-store validation and external LMS/CRM delivery are the next pilot steps.

## Validation and scope

34 regression tests passed locally; the public GitHub Actions clean-checkout run passed on Python 3.13. Chrome desktop/mobile, real Gemini voice, PDF extraction, grounded feedback, voice-to-ticket handoff and the recorded demo were tested. Deployed-cloud checks verified healthy APIs, persisted fact writes, native voice, saved feedback, readiness history, xAPI export and video range playback.

Synthetic microphone speech is labelled. Controlled noise and recorded-store-ambience replay are separate from an actual field pilot. Real-store participant validation and a live external LMS/CRM connection remain next-phase work. Gemini Enterprise agent registration is not claimed as deployed.

## Hosting

Dedicated Google Cloud project `evolvex-retailiq-20261206`, region `asia-south1`, zero minimum instances and one maximum instance. Gemini inference uses Vertex AI with runtime service-account authentication; runtime data is in a private Cloud Storage volume. Model usage is routed to the same credited project. The shared demo uses fictional/public product material and demonstration roles.

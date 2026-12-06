# Archived previous narrated demonstration

This describes the previous recording, preserved in Git history. The canonical MP4 now contains the final Vertex-based recording; see Video_v3_Production_Notes.json. The previous video was a 3 minute 21 second, 1600x900 demonstration with natural Indian-English AI narration, Hindi sales practice, Bengali frontline assistance and an English closing.

The video starts by uploading a fresh fictional flyer, extracting source-linked facts, reviewing them and approving the pack. A deliberately incorrect 30 g claim is checked against the flyer value of 24 g. Bengali assistance retrieves facts and creates a clarification draft; the operator confirms and resolves the manager handoff.

Narration and demo-user speech use Google Cloud Text-to-Speech stock HD voices: `en-IN-Chirp3-HD-Charon`, `hi-IN-Chirp3-HD-Puck` and `bn-IN-Chirp3-HD-Puck`. These are synthetic voices, not recordings or voice clones of the team. Gemini responses and backend actions were generated live against the working application. Extraction waits and long silent pauses are trimmed; responses are not scripted replacements.

Full video decoding, narration/prompt transcription spotchecks, two Hindi and two Bengali interruption events, and the resolved backend ticket were checked. Bengali remains a beta option pending broader language and field validation.

The Word recording script is in `docs/submission/RetailIQ_EvolveX_Recording_Script.docx`. `RetailIQ_EvolveX_Indian_Narration.srt` provides optional English narration captions.

Production tools: `tools/make_video_v2_audio.py`, `tools/record_video_v2.py`, and `tools/render_video_v2.py`. They require an explicitly configured Gemini key and Google Cloud speech access; generated recordings are kept in ignored `artifacts/`.

Voice reference: https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd

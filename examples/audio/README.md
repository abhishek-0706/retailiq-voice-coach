# Audio test fixtures

`synthetic-hinglish-associate.wav` is generated stock-voice speech from Gemini Live for this prototype. It is a scripted test associate, not a recording of a real person or a claim of field validation. It asks for product facts and an unknown country of origin, then confirms a clarification request.

`recorded-supermarket-noise.wav` is a mono 16kHz conversion of **Supermarket prize scan packing bought stuff people.ogg**, by **natalie**, from PDSounds, 7 May 2007, hosted on Wikimedia Commons. It captures checkout scanner beeps, packing and background activity. The source page states public-domain release by the author. No private store recording was collected by this team.

Source and licence: https://commons.wikimedia.org/wiki/File:Supermarket_prize_scan_packing_bought_stuff_people.ogg

Controlled replay command (calls Gemini):

```sh
python -m tools.noise_benchmark --speech examples/audio/synthetic-hinglish-associate.wav --noise examples/audio/recorded-supermarket-noise.wav --language Hindi --snr 10 0 --out artifacts/recorded-store-replay --live
```

This tests synthetic speech mixed with **recorded store ambience**. It remains a controlled replay, not an associate wearing a real device in a store. Compare transcripts and critical entities with a fluent reviewer before drawing a quality conclusion.

# Shruti Natok (শ্রুতি নাটক): Bengali stories into audio dramas

Upload a Bengali story and get back a directed, full-cast audio drama. It has a narrator, a voice for every character, acting that follows the emotion of each scene, music and real sound effects. You can also get it as a video with captions.

The story is **adapted, not read aloud**. The pipeline reads the original, writes a radio-drama script that stays true to it, checks the script against the source, directs the acting line by line, voices it with Sarvam's Bengali voices and mixes it like a sound engineer.

Built for the Sarvam Year-End Hackathon (Dec 2026). Demo: Rabindranath Tagore's *Postmaster* (public domain).

## The pipeline

| Step | What happens | Runs on |
|---|---|---|
| 1. Read | Text, Word, PDF or photos of pages (up to 20); Bengali OCR for scans | Sarvam Vision (Document AI) |
| 2. Understand | Reads the whole story and writes a story bible: tone, characters and how they sound, a scene outline | GLM 5.3 on Sarvam Token Factory |
| 3. Write | Each scene is written **with the original text in front of the writer**: its events, order and key lines are kept, in spoken (chalit) Bengali, with music, sound, pause and emotion cues | GLM 5.3 |
| 4. Check | Each scene is compared with the original: invented details, wrong order, unnatural or modern Bengali; weak scenes go back for one rewrite | Gemini (GLM 5.3 as fallback) |
| 5. Direct the acting | The director reads the whole scene, maps its emotional arc and marks every line: emotion, pace, volume, expressiveness, the pause before it, an acting note. Lines are split where the emotion turns, and small performance words are added where an actor would add them; the code checks that the original words are unchanged | GLM 5.3 |
| 6. Review | Read the script with its acting marks; an editor lets you change lines, marks, sounds, voices and the story before anything is voiced | Web app (Gradio) or Remotion Studio |
| 7. Cast and voice | Sarvam's native Bengali voices play the main roles; the narrator never shares a character's voice; supporting roles are cast by Prism from listening notes. Each line is voiced once and cached | Bulbul v4, Sarvam Prism |
| 8. Mix and edit | Each voice is placed in the scene's space (room echo, offstage lines muffled), with breaths and sighs, emotion-aware timing, room tone, music that ducks under speech, and real CC0 sounds | Python + ffmpeg, or **Remotion** as the editor |
| Output | An MP3 with a chapter per scene, and a 1080p video: a village at dusk drawn in code, a lamp that flickers with the voices, captions in each speaker's colour | Remotion |

The full design and decisions are in [PLAN.md](PLAN.md). The pipeline diagram is in [docs/pipeline.html](docs/pipeline.html).

## What we learned by testing and listening

- **The writer must read the original.** Writing from a summary invented family members and backstory. With the source in the prompt, fidelity jumped.
- **Model choice:** seven Token Factory models were compared on *Postmaster* (`tools/bakeoff.py`). GLM 5.3 understood the story best and wrote the most natural Bengali, so it writes, directs and acts.
- **Native Bengali voices win.** A Bengali listener preferred Sarvam's three native personas (Arnab, Roopa, Bimal) to every general voice, even where automatic ratings disagreed.
- **Acting marks changed everything.** Bulbul takes no written directions, so the director's notes are turned into pace, loudness and expressiveness, phrase splits and performance words. Pitch is never shifted: in an A/B test, pitch shifts made questions fall flat.
- **Credits are tracked per call.** Paid steps show their cost first, and only changed lines are voiced again (`tools/credits.py`).

## Run it

Needs Python 3, ffmpeg and (for Remotion) Node.js.

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
# .env: SARVAM_API_KEY=...   optional: GEMINI_API_KEY, FREESOUND_API_KEY
.venv/bin/python tools/make_sounds.py          # synthesized fallback sounds (assets/synth)
.venv/bin/python app.py                         # web app at http://127.0.0.1:7860
```

**Try the demo** in the web app to load Tagore's *Postmaster* (`examples/postmaster`) without spending credits.

Command line:

```bash
.venv/bin/python tools/write.py out/mystory --minutes 10   # story bible, scenes, checks, acting, casting
.venv/bin/python tools/render.py out/mystory              # voices (shows the cost first) + mix → drama.mp3
.venv/bin/python tools/credits.py                         # credits spent and left
```

Remotion (editor, soundtrack and video):

```bash
cd video && npm install
../.venv/bin/python ../tools/export_edl.py ../out/mystory  # edit decision list from cached voices
npx remotion render src/index.ts Soundtrack ../out/mystory/remotion.mp3 --codec=mp3
npx remotion render src/index.ts DramaVideo ../out/mystory/video.mp4
npx remotion studio src/index.ts                          # the edit on a visual timeline
```

## Credits

Story: Rabindranath Tagore, *Postmaster* (public domain). Sounds: Freesound contributors, CC0 ([assets/freesound/CREDITS.md](assets/freesound/CREDITS.md)). Voices: Sarvam Bulbul.

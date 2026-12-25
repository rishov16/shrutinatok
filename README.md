# Shruti Natok (শ্রুতি নাটক): any Bengali story into an audio drama

Upload a Bengali story (a short story, a long story or a whole novel) and get it back as a directed, full-cast audio drama. It has a narrator, a voice for every character, acting that follows the emotion of each scene, music and real sound effects. You can also get it as a video with captions.

The story is **adapted, not read aloud**. Long texts are broken into chapters, and each chapter into scenes. Every scene is written as a radio-drama script that stays true to the original, checked against the source, directed line by line, voiced with Sarvam's Bengali voices and mixed like a studio production.

Built for the Sarvam Year-End Hackathon (Dec 2026).

![A frame from the Postmaster audio-drama video](examples/postmaster/still.png)

## How a story becomes a drama

```
upload → read → chapters → (per chapter) understand → scenes → write → check → act → review → cast & voice → mix → MP3 / video
```

| Step | What happens | Runs on |
|---|---|---|
| 1. Read | Text, Word, PDF (up to 100 pages, read in 20-page batches) or photos of pages; Bengali OCR for scans; the reading cost is shown first | Sarvam Vision (Document AI) |
| 2. Chapters | Long stories are split into chapters, using their own headings (পরিচ্ছেদ, অধ্যায়, পর্ব, numbered sections, "Chapter") or paragraph breaks. Each chapter becomes an episode. Characters, voices and what happened before are carried from chapter to chapter | `drama/chapters.py` |
| 3. Understand | For each chapter, a story bible: tone, characters and how they sound, and a scene-by-scene outline | GLM 5.3 on Sarvam Token Factory |
| 4. Write | Each scene is written **with the original text in front of the writer**: its events, order and key lines are kept, in spoken (chalit) Bengali, with music, sound, pause and emotion cues | GLM 5.3 |
| 5. Check | Each scene is compared with the original: invented details, wrong order, unnatural or modern Bengali; weak scenes go back for one rewrite | Gemini (GLM 5.3 as fallback) |
| 6. Act | The director reads the whole scene, maps its emotional arc and marks every line: emotion, pace, volume, expressiveness, the pause before it, an acting note. Lines are split where the emotion turns, and small performance words are added where an actor would add them (the original words are checked to be unchanged) | GLM 5.3 |
| 7. Review | Read the script with its acting marks, and edit lines, marks, sounds, voices or the story before anything is voiced | Web app (Gradio) |
| 8. Cast and voice | Sarvam's native Bengali voices play the main roles, the narrator never shares a character's voice, and voices stay the same across chapters. Each line is voiced once and cached | Bulbul v4, Sarvam Prism |
| 9. Mix and edit | Each voice is placed in the scene's space (room echo, offstage lines muffled), with breaths and sighs, emotion-aware timing, room tone, music that ducks under speech, and real CC0 sounds; chapters are joined with chapter markers | Python + ffmpeg, or **Remotion** as the editor |
| Output | An MP3 with chapters, and a 1080p video: a scene drawn in code, a lamp that flickers with the voices, captions in each speaker's colour | Remotion |

The design and decisions are in [PLAN.md](PLAN.md). The pipeline diagram is in [docs/pipeline.html](docs/pipeline.html).

## Example: Rabindranath Tagore's *Postmaster*

A public-domain classic of about 11,000 characters (one chapter, five scenes), used to develop and test the pipeline. Everything is in [examples/postmaster/](examples/postmaster/):

| File | What it is |
|---|---|
| [scene1_video.mp4](examples/postmaster/scene1_video.mp4) | **Latest pipeline, as video** (1:06): the opening of scene 1 with captions, made in Remotion |
| [scene1_excerpt.mp3](examples/postmaster/scene1_excerpt.mp3) | The same excerpt as audio: GLM 5.3 script checked against Tagore, director's acting marks, native Bengali voices, Remotion mix |
| [scene1_excerpt_script.txt](examples/postmaster/scene1_excerpt_script.txt) | That excerpt's script, with every acting mark, e.g. `RATAN (tender · slow · soft · pause 900 · "soft confession"): …` |
| [drama.mp3](examples/postmaster/drama.mp3) | The first full version (9:21, all five scenes), from the early pipeline before the acting pass and the fidelity check; also the free demo in the web app |
| [story.txt](examples/postmaster/story.txt), [bible.json](examples/postmaster/bible.json), [scenes.json](examples/postmaster/scenes.json) | The source text, the story bible and the scene scripts behind the full version |

## What we learned by testing and listening

- **The writer must read the original.** Writing from a summary invented family members and backstory. With the source in the prompt, the scenes became faithful.
- **Model choice:** seven Token Factory models were compared on *Postmaster* (`tools/bakeoff.py`). GLM 5.3 understood the story best and wrote the most natural Bengali, so it writes, directs and acts.
- **Native Bengali voices win.** A Bengali listener preferred Sarvam's three native personas (Arnab, Roopa, Bimal) to every general voice, even where automatic ratings disagreed.
- **Acting marks changed everything.** Bulbul takes no written directions, so the director's notes become pace, loudness and expressiveness, phrase splits and performance words. Pitch is never shifted: in an A/B test, pitch shifts made questions fall flat.
- **Credits are tracked per call.** Every paid step shows its cost first, chapters are processed one at a time, and only changed lines are voiced again (`tools/credits.py`).

## Run it

Needs Python 3, ffmpeg and (for Remotion) Node.js.

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
# .env: SARVAM_API_KEY=...   optional: GEMINI_API_KEY, FREESOUND_API_KEY
.venv/bin/python tools/make_sounds.py          # synthesized fallback sounds (assets/synth)
.venv/bin/python app.py                         # web app at http://127.0.0.1:7860
```

In the web app, upload a story, pick a chapter and a length, and press **Write the drama**. **Try the demo** loads *Postmaster* without spending credits.

Command line, for a story in `out/mystory/story.txt`:

```bash
.venv/bin/python tools/write.py out/mystory                # short story, or chapter 1 of a long one
.venv/bin/python tools/write.py out/mystory --chapter 2    # another chapter (or --all)
.venv/bin/python tools/render.py out/mystory/ch02         # voices (shows the cost first) + mix
.venv/bin/python tools/assemble.py out/mystory            # join the chapter dramas, one marker per chapter
.venv/bin/python tools/credits.py                         # credits spent and left
```

Remotion (editor, soundtrack and video), for any rendered chapter:

```bash
cd video && npm install
../.venv/bin/python ../tools/export_edl.py ../out/mystory/ch01   # edit decision list from cached voices
npx remotion render src/index.ts Soundtrack ../out/mystory/ch01/remotion.mp3 --codec=mp3
npx remotion render src/index.ts DramaVideo ../out/mystory/ch01/video.mp4
npx remotion studio src/index.ts                                  # the edit on a visual timeline
```

## Credits

Example story: Rabindranath Tagore, *Postmaster* (public domain). Sounds: Freesound contributors, CC0 ([assets/freesound/CREDITS.md](assets/freesound/CREDITS.md)). Voices: Sarvam Bulbul.

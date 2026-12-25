# Shruti Natok — Bengali stories into audio dramas

Upload a Bengali story and get a full-cast audio drama back: a narrator, a voice for every character, music that follows the mood, and sound effects. The story is **dramatized**, not read aloud. The app reads the whole story, writes a new radio-drama script with its own sound directions, voices it with Sarvam's Bulbul, and mixes it like a sound engineer.

Built for the Sarvam Year-End Hackathon (Dec 2026).

## Pipeline

1. **Read the file:** Sarvam Vision (Document AI) does Bengali OCR for PDFs, scans and Word files.
2. **Understand:** an LLM on Sarvam's Token Factory reads the whole story and writes a story bible: characters, voices and a scene outline.
3. **Write scenes:** dialogue in spoken Bengali plus music, sound-effect, pause and emotion cues, in a compact screenplay format.
4. **Review:** edit the script and directions before any audio is made.
5. **Cast:** Bulbul voices are matched to each character's gender and age.
6. **Voice:** Bulbul TTS, with each emotion mapped to pace, pitch and loudness. Clips are cached.
7. **Mix:** ffmpeg and numpy. Music ducks under speech; fades, loops, stings and echo for ghosts. Exports an MP3 with chapters.

See [PLAN.md](PLAN.md) for the full design and [docs/pipeline.html](docs/pipeline.html) for the diagram.

## Run it

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # needs ffmpeg on PATH
echo "SARVAM_API_KEY=..." > .env
.venv/bin/python tools/make_sounds.py        # synthesize the starter sound pack (assets/synth)
.venv/bin/python tools/render.py out/test    # render a written drama (bible.json + scenes.json)
.venv/bin/python tools/credits.py            # credit spend so far
```

Optional: add `FREESOUND_API_KEY` to `.env` and run `tools/fetch_freesound.py` to swap in real CC0 recordings.

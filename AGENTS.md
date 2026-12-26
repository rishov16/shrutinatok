# Using Shruti Natok from a coding agent

Shruti Natok is a programmable harness for audio drama, in the way Remotion is for video. Any coding agent can drive it with one command-line tool, `tools/shruti.py`, from a Bengali story to a finished, cast and directed audio drama.

## Before you start

- Python environment: `python -m venv .venv && .venv/bin/pip install -r requirements.txt`, plus ffmpeg.
- `.env` must contain `SARVAM_API_KEY` and `GEMINI_API_KEY`. Never print or commit these keys.
- For editing and video: Node.js, and `npm install` once in `video/`.

## Rule for every paid step

Commands that call Sarvam (and Gemini) cost money. Each one prints its estimated cost and stops unless `--yes` is given. **Always show that cost to the person and wait for their approval before re-running with `--yes`.** `tools/credits.py` shows what has been spent.

## The workflow

```bash
S=".venv/bin/python tools/shruti.py"

$S plan story.txt --minutes 10 --out out/mystory    # understand the story; episodes and scenes (cost shown)
$S status out/mystory                               # the layout: scenes, what is written, costs
$S audition out/mystory                             # auditions: Gemini listens, calls voices back, casts (cost shown)
$S write  out/mystory --episode 1 --scenes 1,2      # write from the original, check, direct the acting (cost shown)
$S render out/mystory --episode 1 --scenes 1,2      # voice with the cast, edit in Remotion → MP3 (cost shown)
$S video  out/mystory --episode 1 --scenes 1,2      # the video (free once voiced)
```

Work one section at a time (a scene or an episode), and let the person hear each result before going on.

## Casting

Gemini is the casting director. `audition` records every candidate voice for every role reading that role's audition line, and Gemini listens to every take. Where no take is right yet, Gemini calls a Sarvam voice back with notes (a new pitch, pace or expressiveness, or another voice) and hears the new take next to the best so far, for up to two more rounds; then it casts. The command shows the cost of the first hearing and the most the callbacks may add. The harness checks the result: one voice per role, and the narrator never shares a voice with a character. Rendering needs the cast, so hold the auditions before the first render.

The takes stay in `<project>/auditions/`: one folder per role, `manifest.json` with the roles, lines and every round of the casting session, and `index.html`, a page where the person can listen to every take and read Gemini's notes.

## Where things are

| Path | What it is |
|---|---|
| `<project>/plan.json` | Episodes and their lengths |
| `<project>/epNN/bible.json` | The story bible and scene outline for episode NN |
| `<project>/epNN/scene_K.json` | A written scene: dialogue, sound cues, acting marks |
| `<project>/cast.json`, `auditions.json` | The cast and how Gemini chose it |
| `<project>/auditions/` | Every audition take, and a listening page |
| `<project>/epNN/drama_scenes_*.mp3` | Rendered audio |

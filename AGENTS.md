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
$S make   out/mystory --episode 1 --scenes 1,2      # the whole company for a section → MP3 (cost shown)
$S video  out/mystory --episode 1 --scenes 1,2      # the video (free once voiced)
```

Work one section at a time (a scene or an episode), and let the person hear each result before going on. The same steps also run one at a time: `audition`, `write`, `render`.

## Casting

The narrator is always Sarvam's Bimal (`bimal_bn_suspense`), so only the characters audition. Gemini is the casting director. It writes a casting brief for each character, picks the candidates from the whole voice catalogue (Sarvam's native Bengali voices and every Bulbul v3 voice; eight for a lead, five for a supporting role, three for a minor one), and `audition` records each candidate reading that character's audition line; Gemini listens to every take against the brief. Where no take is right yet, Gemini calls a Sarvam voice back with notes (a new pitch, pace or expressiveness, or another voice) and hears the new take next to the best so far, for up to four more rounds, until it is satisfied; then it casts. The command shows the cost of the first hearing and the most the callbacks may add. The harness checks the result: one voice per role, and no character may use the narrator's voice. Casting happens on its own the first time a story is voiced, and its cost is included in the cost `make` and `render` show.

Casting runs behind the scenes; the audience never sees the auditions. The takes stay in `<project>/auditions/` (one folder per role, and `manifest.json` with the roles, their briefs, the lines and every round of the casting session) for debugging. To re-cast one role in a story that is already cast, `drama.auditions.recast(folder, role, line)` runs the same session for that role alone (in `<project>/recast_<role>/`) and replaces its voice in `cast.json`; then re-render the scenes.

## The agents

`make` runs every agent for the section, in order: the writer-director (Gemini; scenes not yet written), the casting director (the first section of a story), the sound director (each scene, once), the voice, Remotion's edit, and the final check: code first measures every line against Hindi and Odia references of the section (translated by Gemini, performed by Sarvam's Shubh and Barsha) and re-voices the lines that are flatter or more overdone; then Gemini hears the Hindi reference, listens to the mix with the measurements beside it, and sends notes to the sound director, the editor or the voice, or hands a line whose voice cannot carry the feeling to the narrator (Bimal; automatic for a line flagged again after a retake), before Remotion edits again (up to two rounds). The README's "The agents" section has the diagram and the settings you can change. The final check's notes for each section are kept next to its MP3 (`drama_scenes_*.production.json`).

## Where things are

| Path | What it is |
|---|---|
| `<project>/plan.json` | Episodes and their lengths |
| `<project>/epNN/bible.json` | The story bible and scene outline for episode NN |
| `<project>/epNN/scene_K.json` | A written scene: dialogue, sound cues, acting marks |
| `<project>/cast.json`, `auditions.json` | The cast and how Gemini chose it |
| `<project>/auditions/` | Every audition take (behind the scenes) |
| `<project>/epNN/drama_scenes_*.mp3` | Rendered audio |

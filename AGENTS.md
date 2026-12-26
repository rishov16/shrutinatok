# Using Shruti Natok from a coding agent

Shruti Natok is a programmable harness for audio drama, in the way Remotion is for video. Any coding agent (Claude Code, Codex, Cursor, Gemini CLI and others) can drive it with one command-line tool, `tools/shruti.py`, from a Bengali story to a finished, cast and directed audio drama.

## Before you start

- Python environment: `python -m venv .venv && .venv/bin/pip install -r requirements.txt`, plus ffmpeg.
- `.env` must contain `SARVAM_API_KEY`. Add `GEMINI_API_KEY` if you cannot listen to audio yourself (see casting below). Never print or commit these keys.
- For editing and video: Node.js, and `npm install` once in `video/`.

## Rule for every paid step

Commands that call Sarvam (and Gemini) cost money. Each one prints its estimated cost and stops unless `--yes` is given. **Always show that cost to the person and wait for their approval before re-running with `--yes`.** `tools/credits.py` shows what has been spent.

## The workflow

```bash
S=".venv/bin/python tools/shruti.py"

$S plan story.txt --minutes 10 --out out/mystory    # understand the story; episodes and scenes (cost shown)
$S status out/mystory                               # the layout: scenes, what is written, costs

$S audition prepare out/mystory                     # record every candidate voice for every role (cost shown)
#   → casting: see below; ends with out/mystory/cast.json

$S write  out/mystory --episode 1 --scenes 1,2      # write from the original, check, direct the acting (cost shown)
$S render out/mystory --episode 1 --scenes 1,2      # voice with the cast, edit in Remotion → MP3 (cost shown)
$S video  out/mystory --episode 1 --scenes 1,2      # the video (free once voiced)
```

Work one section at a time (a scene or an episode), and let the person hear each result before going on.

## You may be the casting director

`audition prepare` writes an audition packet in `<project>/auditions/`:

- one folder per role, holding that role's takes as WAV files, all reading the role's audition line;
- `manifest.json`: the roles (who they are, how they should sound), the lines and the take ids;
- `index.html`: a listening page for a person;
- `README.md`: these rules, for whoever casts.

**If you can listen to audio**, listen to every take and choose one per role. One voice per role: variants of the same voice, like `arnab…_up_0.10` and `arnab…_down_0.12`, count as the same voice. The narrator must never share a voice with a character. Write your choice to `<project>/auditions/verdict.json`:

```json
{
  "cast":  {"narrator": "narrator:bimal_bn_suspense", "postmaster": "postmaster:arnab_bn_conversation-0.12"},
  "notes": {"narrator": "deep and steady", "postmaster": "a young, warm baritone"}
}
```

Then apply it. The harness checks it and refuses a verdict that breaks the rules:

```bash
$S audition apply out/mystory --by "your agent's name"
```

**If you cannot listen to audio, do not cast.** Don't choose from file names or the measurements in the manifest. Let Gemini listen instead:

```bash
$S audition decide out/mystory --judge gemini
```

A person can also cast: open `auditions/index.html`, listen, and write `verdict.json` the same way.

## Where things are

| Path | What it is |
|---|---|
| `<project>/plan.json` | Episodes and their lengths |
| `<project>/epNN/bible.json` | The story bible and scene outline for episode NN |
| `<project>/epNN/scene_K.json` | A written scene: dialogue, sound cues, acting marks |
| `<project>/cast.json`, `auditions.json` | The cast and how it was chosen |
| `<project>/epNN/drama_scenes_*.mp3` | Rendered audio |

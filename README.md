# Shruti Natok · শ্রুতি নাটক

**Any Bengali story, from a short story to a whole novel, turned into a directed, full-cast audio drama.**

Shruti Natok adapts a story the way a radio-drama company would. It understands the story, plans it as episodes and scenes sized to the length you want, lets you choose which part to produce, writes a script that stays true to the original, checks the script against the source, directs the acting line by line, and voices every character with Sarvam's native Bengali voices. Remotion then edits and mixes it like a studio production, with music, real sound effects and a sense of space. Every drama comes as audio, and can also come as a video with captions.

Built on Sarvam AI for the Sarvam Year-End Hackathon, December 2026.

<p align="center">
  <img src="examples/postmaster/how_it_works.gif" width="864" alt="Animation: a passage of Tagore's Postmaster becomes a plan, a script with acting marks, voiced and mixed tracks, and a finished audio-drama scene">
</p>
<p align="center"><sub>One moment of Tagore's <i>Postmaster</i>, from the original text to the finished scene.</sub></p>

## Watch and listen

<p align="center">
  <a href="https://youtu.be/Doop3sNMs64"><img src="examples/postmaster/video_thumbnail.jpg" width="720" alt="Play the Postmaster audio-drama video on YouTube"></a>
</p>
<p align="center"><b><a href="https://youtu.be/Doop3sNMs64">Watch on YouTube</a></b> · Tagore's <i>Postmaster</i>, opening of scene 1, with sound and captions (1:06)</p>

| | |
|---|---|
| Video | [YouTube](https://youtu.be/Doop3sNMs64) · [MP4 in this repository](examples/postmaster/scene1_video.mp4) |
| Audio, latest pipeline | [scene1_excerpt.mp3](examples/postmaster/scene1_excerpt.mp3): script checked against Tagore, director's acting marks, native Bengali voices, Remotion mix |
| Script with acting marks | [scene1_excerpt_script.txt](examples/postmaster/scene1_excerpt_script.txt) |
| Full story | All five scenes are being remade with the current pipeline, scene by scene. |

## How it works

```mermaid
flowchart TD
    U["Bengali story<br/>text, Word, PDF or photos of pages"] --> R["Read<br/>Sarvam Vision"]
    R --> C["Split into episodes<br/>by chapters or paragraph breaks"]
    C --> P["Understand and plan<br/>scenes for each episode,<br/>sized to your chosen length<br/>GLM 5.3"]
    P --> AU["Hold auditions<br/>voices read a line in character;<br/>cast by your coding agent<br/>(if it can listen) or by Gemini<br/>Sarvam Bulbul"]
    AU --> L(["You choose a section:<br/>one scene or a whole episode"])
    L --> W

    subgraph SEC["For the section you choose"]
        direction TB
        W["Write each scene<br/>from the original text<br/>GLM 5.3"] --> K{"Check against<br/>the original<br/>Gemini"}
        K -- "needs work" --> W
        K -- "faithful" --> A["Direct the acting<br/>emotion, pace, pauses, notes<br/>GLM 5.3"]
        A --> S["Voice<br/>each role in the voice<br/>it won at the auditions<br/>Sarvam Bulbul"]
        S --> M["Edit and mix<br/>space, breaths, music, sound<br/>Remotion"]
    end

    M --> O1["Audio drama<br/>MP3 with chapter markers"]
    M --> O2["Video<br/>scene, captions, credits<br/>Remotion"]

    classDef sarvam fill:#b3001b,stroke:#7a0012,color:#ffffff
    classDef step fill:#fff7f7,stroke:#b3001b,color:#1b1212
    classDef io fill:#1b1212,stroke:#1b1212,color:#ffffff
    class R,P,AU,W,A,S sarvam
    class C,L,K,M step
    class U,O1,O2 io
    style SEC fill:#fbeef0,stroke:#b3001b,color:#1b1212
```

<sub>Red: Sarvam products. White: other tools. Dark: input and output.</sub>

| Step | What happens |
|---|---|
| **Read** | Text, Word, PDF (up to 100 pages, read in batches of 20) or photos of pages. Scans are read with Bengali OCR, and the reading cost is shown first. |
| **Episodes** | Long stories are split by their own headings (পরিচ্ছেদ, অধ্যায়, পর্ব, numbered sections, "Chapter") or at paragraph breaks. Each part becomes an episode, and characters, voices and the story so far carry over from one episode to the next. |
| **Plan** | The story is understood and laid out before anything is written. You choose the total length; it is shared across the episodes, and each episode gets a story bible (tone, period, the characters and how each should sound) and a scene-by-scene outline sized to its share. The layout shows every scene with its length and the cost to write and to voice it. |
| **Auditions** | Every story is cast like a real production. GLM 5.3 writes one audition line per role, in character. A shortlist of voices reads it for each role: Sarvam's native Bengali voices first (with pitch variants for age), then the best-rated general voices of the right gender. The casting director listens to every take and chooses: your own coding agent if it can listen to audio, otherwise Gemini (which scores fit, naturalness and Bengali), or you. The harness checks the choice: one voice per role, and the narrator never shares a character's voice. |
| **Choose** | You pick what to generate: a single scene or a whole episode. Only that section is written and voiced, so you spend only on what you choose. |
| **Write** | Each scene is written with the original text in front of the writer. Its events, their order and its key lines are kept, in natural spoken (chalit) Bengali, with cues for music, sound, pauses and emotion. |
| **Check** | Each scene is compared with the original for invented details, wrong order and unnatural or modern Bengali. A weak scene goes back to the writer once, with notes. |
| **Direct** | The director reads the whole scene, maps its emotional arc and marks every line: emotion, pace, volume, expressiveness, the pause before it and an acting note. Lines are split where the emotion turns, and small performance words are added where an actor would add them. The code checks that the original words are unchanged. |
| **Voice** | Each role is voiced by the voice it won at the auditions, the same in every episode. Each line is voiced once and cached, so a change only pays for the lines that changed. |
| **Edit and mix** | Remotion is the editor. Every line, breath, sound and music cue becomes a track on its timeline, and the mixing runs as code: music drops under speech, swells between lines and fades, and ambience loops under each scene. Each voice is first placed in the scene's space (a room's echo, offstage lines muffled and distant), with timing that follows the emotion and a faint room tone. The result is mastered to broadcast loudness with a chapter marker per scene. A built-in Python mixer takes over if Remotion is not installed. |

## Built with

| | Used for |
|---|---|
| **Sarvam Vision** (Document AI) | Reading uploads, including scanned Bengali pages |
| **Sarvam Token Factory: GLM 5.3** | Story bible, scene writing, the director's review and acting marks |
| **Sarvam Bulbul** (v4 native Bengali voices, v3) | Every voice in the drama |
| **Sarvam Prism** (Decisions API) | Choosing voices for supporting roles |
| **Sarvam Saaras** (speech-to-text) | Checking how clearly each voice speaks Bengali |
| **Sarvam Voice Agents** | An experiment in improvised rehearsal ([tools/rehearse.py](tools/rehearse.py)) |
| Gemini | Casting from the auditions when your coding agent can't listen; checking each scene against the original |
| Remotion | The editor and mixer for every drama, the video, and the animation above |
| Freesound (CC0), ffmpeg, Gradio | Sound effects, audio processing, the web app |

## What we learned

- **The writer must read the original.** Writing from a summary invented family members and backstory. With the source text in the prompt, the scenes became faithful to Tagore.
- **Choosing the model.** Seven Token Factory models were compared on *Postmaster* ([tools/bakeoff.py](tools/bakeoff.py)). GLM 5.3 understood the story best and wrote the most natural Bengali, so it writes, reviews and directs.
- **Native Bengali voices win.** A Bengali listener preferred Sarvam's three native personas (Arnab, Roopa and Bimal) to every general voice. That is why auditions start with the native voices, including pitch variants: a slightly lowered Arnab won the Postmaster's role over every alternative.
- **Acting marks changed everything.** Bulbul takes no written directions, so the director's notes are translated into pace, loudness and expressiveness, phrase splits and performance words. Pitch is never shifted: in a side-by-side test, pitch shifts made questions fall flat.
- **Every rupee is tracked.** Paid steps show their cost before they run, chapters are processed one at a time, and only changed lines are voiced again ([tools/credits.py](tools/credits.py)).

## Quick start

Requires Python 3.10 or later, ffmpeg and, for Remotion, Node.js.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
echo "SARVAM_API_KEY=..." > .env              # optional: GEMINI_API_KEY, FREESOUND_API_KEY
.venv/bin/python tools/make_sounds.py         # fallback sound pack
.venv/bin/python app.py                       # web app on http://127.0.0.1:7860
```

In the web app: upload a story, choose the total length and press **Plan the drama**. The layout of episodes and scenes appears, with the time and cost of each. Press **Hold auditions** to cast the voices, then choose a section and press **Write this section** and **Render this section** (voices, edited in Remotion). **See an example plan** opens *Postmaster* without spending credits.

From the command line, for a story saved as `out/mystory/story.txt`:

```bash
.venv/bin/python tools/write.py out/mystory               # a short story, or chapter 1 of a long one
.venv/bin/python tools/write.py out/mystory --chapter 2   # another chapter (or --all)
.venv/bin/python tools/render.py out/mystory/ch02        # voices (cost shown first) and mix
.venv/bin/python tools/assemble.py out/mystory           # join chapters, one marker per chapter
.venv/bin/python tools/credits.py                        # credits spent and left
```

`render.py` and the web app edit with Remotion automatically when Node.js and `video/node_modules` are present (run `npm install` in `video/` once). The video and the visual timeline:

```bash
cd video && npm install
../.venv/bin/python ../tools/export_edl.py ../out/mystory/ch01     # edit decision list
npx remotion render src/index.ts DramaVideo ../out/mystory/ch01/drama.mp4
npx remotion studio src/index.ts                                    # the edit on a timeline
```

## Use it with your coding agent

Shruti Natok is a programmable harness, in the way Remotion is for video. Your own coding agent (Claude Code, Codex, Cursor, Gemini CLI and others) can drive it end to end with one command-line tool, and act as the casting director if it can listen to audio. [AGENTS.md](AGENTS.md) has the full guide for agents.

```bash
S=".venv/bin/python tools/shruti.py"
$S plan story.txt --minutes 10 --out out/mystory     # understand and lay out the drama
$S audition prepare out/mystory                      # record the auditions → out/mystory/auditions/
$S audition apply out/mystory                        # after your agent (or you) writes auditions/verdict.json
$S audition decide out/mystory --judge gemini        # …or let Gemini listen and cast
$S write out/mystory --episode 1 --scenes 1,2        # write, check and direct
$S render out/mystory --episode 1 --scenes 1,2       # voice and edit in Remotion
```

Every paid command prints its cost and runs only with `--yes`.

## Project structure

```
app.py                 web app: plan the drama, choose a section, write it, render it
drama/
  ingest.py            reading uploads (Sarvam Vision), long PDFs in batches
  chapters.py          splitting stories into episodes
  plan.py              planning episodes and scenes to a length; writing and rendering a chosen section
  bible.py             story bible per chapter (GLM 5.3)
  script.py            scene writing from the original, screenplay format, cleanup
  director.py          review against the original, writer–director loop, casting
  performance.py       acting pass: arc, marks, phrases, performance words
  auditions.py         auditions: lines, shortlists, recording, Gemini's verdict, the cast
  voice.py             voicing with cache (Bulbul), fallback casting rules
  prism_cast.py        supporting-role casting (Sarvam Prism)
  remotion.py          the default editor: edit list → Remotion mix → mastering, chapters
  edl.py               edit decision list for Remotion
  mix.py, dsp.py       voice placement (space, distance, breaths, timing); fallback mixer
  credits.py           credit ledger
tools/shruti.py        the harness's command-line tool: plan, audition, write, render, video
tools/                 other tools (assemble, credits, bake-off, voice catalogue, sounds)
AGENTS.md              how a coding agent drives the harness and casts the voices
video/                 Remotion project: the editor (Edit), video, animation, thumbnail
examples/postmaster/   the worked example: video, audio, acting-marked script, and the plan used by the web app
assets/                sound effects (Freesound CC0), voice catalogue
```

Development notes and design decisions: [PLAN.md](PLAN.md).

## Credits

Example story: Rabindranath Tagore, *Postmaster* (public domain). Sound effects: Freesound contributors, CC0 ([list](assets/freesound/CREDITS.md)). Voices: Sarvam Bulbul.

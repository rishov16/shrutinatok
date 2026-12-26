# Shruti Natok · শ্রুতি নাটক

**Any Bengali story, from a short story to a whole novel, turned into a directed, full-cast audio drama.**

Shruti Natok adapts a story the way a radio-drama company would. It understands the story, plans it as episodes and scenes sized to the length you want, lets you choose which part to produce, writes a script that stays true to the original, checks the script against the source, directs the acting line by line, and voices every character with Sarvam's native Bengali voices. Remotion then edits and mixes it like a studio production, with music, real sound effects and a sense of space. Every drama comes as audio, and can also come as a video with captions.

Built on Sarvam AI for the Sarvam Year-End Hackathon, December 2026.

<p align="center">
  <img src="examples/postmaster/how_it_works.gif" width="864" alt="Animation: a passage of Tagore's Postmaster becomes a plan, a script with acting marks, auditions where Gemini calls a voice back, voiced and mixed tracks, and a finished audio-drama scene">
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
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#ffffff", "primaryTextColor": "#1f1f1f", "primaryBorderColor": "#e6e6e6", "lineColor": "#81a0e9", "clusterBkg": "#fafcff", "clusterBorder": "#d2dff9", "edgeLabelBackground": "#fcfcfc", "titleColor": "#212191"}, "flowchart": {"curve": "basis", "nodeSpacing": 30, "rankSpacing": 38, "padding": 14}}}%%
flowchart TD
    U(["<b>Your Bengali story</b><br/>text · Word · PDF · page photos"])

    subgraph S1["01 · UNDERSTAND#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;"]
        direction TB
        R["<b>Read</b><br/>Sarvam Vision"]
        C["<b>Split into episodes</b><br/>by chapters or paragraphs"]
        P["<b>Plan the scenes</b><br/>sized to your chosen length<br/>GLM 5.3 on Sarvam"]
        R --> C --> P
    end

    L(["<b>You choose a section</b><br/>one scene or a whole episode;<br/>the rest runs behind the scenes"])

    subgraph S2["02 · WRITE#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;"]
        direction TB
        W["<b>Write</b> each scene<br/>from the original text<br/>GLM 5.3 on Sarvam"]
        K{{"<b>Check</b><br/>against the original<br/>Gemini"}}
        A["<b>Direct the acting</b><br/>emotion · pace · pauses<br/>GLM 5.3 on Sarvam"]
        W --> K
        K -. "needs work" .-> W
        K -- "faithful" --> A
    end

    subgraph S3["03 · CAST, ONCE PER STORY#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;"]
        direction TB
        AU["<b>Auditions</b><br/>every candidate voice reads<br/>a line in character<br/>Sarvam Bulbul"]
        G{{"<b>Casting director</b><br/>listens, scores, casts<br/>Gemini"}}
        AU --> G
        G -. "call back with notes:<br/>pitch · pace · expressiveness" .-> AU
    end

    subgraph S4["04 · PRODUCE#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;#160;"]
        direction TB
        V["<b>Voice</b><br/>each role in its cast voice<br/>Sarvam Bulbul"]
        M["<b>Edit and mix</b><br/>space · music · sound<br/>Remotion"]
        V --> M
    end

    U --> R
    P --> L
    L --> W
    A --> AU
    G -- "cast" --> V
    M --> O1(["<b>Audio drama</b><br/>MP3 with chapter markers"])
    M --> O2(["<b>Video</b><br/>scene · captions · credits"])

    classDef sarvam fill:#ffffff,stroke:#f9730c,stroke-width:2px,color:#1f1f1f
    classDef gemini fill:#e8effc,stroke:#4250d5,stroke-width:2px,color:#11115b
    classDef remotion fill:#1e2033,stroke:#1e2033,color:#ffffff
    classDef plain fill:#ffffff,stroke:#cccccc,stroke-width:1px,color:#1f1f1f
    classDef you fill:#fff8e6,stroke:#feb12b,stroke-width:1.5px,color:#1f1f1f
    classDef story fill:#212191,stroke:#212191,color:#ffffff
    classDef result fill:#f9730c,stroke:#e6651b,color:#ffffff
    class R,P,AU,W,A,V sarvam
    class G,K gemini
    class M remotion
    class C plain
    class L you
    class U story
    class O1,O2 result
    style S1 fill:#fafcff,stroke:#d2dff9,color:#212191
    style S2 fill:#fafcff,stroke:#d2dff9,color:#212191
    style S3 fill:#fafcff,stroke:#d2dff9,color:#212191
    style S4 fill:#fafcff,stroke:#d2dff9,color:#212191
    linkStyle default stroke:#81a0e9,stroke-width:2px
```

<p align="center"><sub>Orange outline: Sarvam AI · Indigo: Gemini · Dark: Remotion · Yellow: your choice</sub></p>

| Step | What happens |
|---|---|
| **Read** | Text, Word, PDF (up to 100 pages, read in batches of 20) or photos of pages. Scans are read with Bengali OCR, and the reading cost is shown first. |
| **Episodes** | Long stories are split by their own headings (পরিচ্ছেদ, অধ্যায়, পর্ব, numbered sections, "Chapter") or at paragraph breaks. Each part becomes an episode, and characters, voices and the story so far carry over from one episode to the next. |
| **Plan** | The story is understood and laid out before anything is written. You choose the total length; it is shared across the episodes, and each episode gets a story bible (tone, period, the characters and how each should sound) and a scene-by-scene outline sized to its share. The layout shows every scene with its length and the cost to write and to voice it. |
| **Choose** | You pick a section, a single scene or a whole episode, and press one button. Everything after that happens behind the scenes, and only that section is made, so you spend only on what you choose. |
| **Write** | Each scene is written with the original text in front of the writer. Its events, their order and its key lines are kept, in natural spoken (chalit) Bengali, with cues for music, sound, pauses and emotion. |
| **Check** | Each scene is compared with the original for invented details, wrong order and unnatural or modern Bengali. A weak scene goes back to the writer once, with notes. |
| **Direct** | The director reads the whole scene, maps its emotional arc and marks every line: emotion, pace, volume, expressiveness, the pause before it and an acting note. Lines are split where the emotion turns, and small performance words are added where an actor would add them. The code checks that the original words are unchanged. |
| **Cast** | Behind the scenes, the first time a story is voiced, it is cast like a real production at auditions. GLM 5.3 writes one audition line per role, in character. A shortlist of voices reads it for each role: Sarvam's native Bengali voices first (with pitch variants for age), then the best-rated general voices of the right gender. Gemini, the casting director, listens to every take and scores its fit, naturalness and Bengali. Where no take is right yet, it calls a Sarvam voice back with notes (a new pitch, pace or expressiveness, or another voice), hears the new take next to the best so far, and repeats for up to two more rounds before it casts every role. Callbacks have their own spending cap, included in the cost shown before you make the section. The harness checks the choice: one voice per role, and the narrator never shares a character's voice. |
| **Voice** | Each role is voiced by the voice it won at the auditions, the same in every episode. Each line is voiced once and cached, so a change only pays for the lines that changed. |
| **Edit and mix** | Remotion is the editor. Every line, breath, sound and music cue becomes a track on its timeline, and the mixing runs as code: music drops under speech, swells between lines and fades, and ambience loops under each scene. Each voice is first placed in the scene's space (a room's echo, offstage lines muffled and distant), with timing that follows the emotion and a faint room tone. The result is mastered to broadcast loudness with a chapter marker per scene. A built-in Python mixer takes over if Remotion is not installed. |

## Built with

| | Used for |
|---|---|
| **Sarvam Vision** (Document AI) | Reading uploads, including scanned Bengali pages |
| **Sarvam Token Factory: GLM 5.3** | Story bible, scene writing, the director's review and acting marks |
| **Sarvam Bulbul** (v4 native Bengali voices, v3) | Every voice in the drama |
| **Sarvam Prism** (Decisions API) | Choosing voices for supporting roles in the first casting flow, before auditions |
| **Sarvam Saaras** (speech-to-text) | Checking how clearly each voice speaks Bengali |
| **Sarvam Voice Agents** | An experiment in improvised rehearsal ([tools/rehearse.py](tools/rehearse.py)) |
| Gemini | The casting director: listening to the auditions, calling voices back with notes and casting every role; checking each scene against the original |
| Remotion | The editor and mixer for every drama, the video, and the animation above |
| Freesound (CC0), ffmpeg, Gradio | Sound effects, audio processing, the web app |

The videos, the web app and the diagram follow Sarvam AI's visual language: Sarvam's colour palette, an orange sun with an indigo halo, light display type and pill-shaped controls. Free fonts (Instrument Sans, Figtree, DM Mono, Anek Bangla, Hind Siliguri) stand in for Sarvam's licensed typefaces, and Sarvam's logos are not used.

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

In the web app: upload a story, choose the total length and press **Plan the drama**. The layout of episodes and scenes appears, with the time and cost of each. Choose a section and press **Make this section**: it is written, checked, directed, cast (the first time), voiced and edited in Remotion behind the scenes, and plays on the page. **See an example** opens *Postmaster* without spending credits.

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

Shruti Natok is a programmable harness, in the way Remotion is for video. Any coding agent can drive it end to end with one command-line tool, and so can you, by hand. [AGENTS.md](AGENTS.md) has the guide for agents.

```bash
S=".venv/bin/python tools/shruti.py"
$S plan story.txt --minutes 10 --out out/mystory     # understand and lay out the drama
$S make out/mystory --episode 1 --scenes 1,2         # write, check, direct, cast (first time), voice, edit
```

Every paid command prints its cost and runs only with `--yes`. `audition`, `write` and `render` run the same steps one at a time.

## Project structure

```
app.py                 web app: plan the drama, choose a section, make it
drama/
  ingest.py            reading uploads (Sarvam Vision), long PDFs in batches
  chapters.py          splitting stories into episodes
  plan.py              planning episodes and scenes to a length; writing and rendering a chosen section
  bible.py             story bible per chapter (GLM 5.3)
  script.py            scene writing from the original, screenplay format, cleanup
  director.py          review against the original, writer–director loop, casting
  performance.py       acting pass: arc, marks, phrases, performance words
  auditions.py         auditions: lines, shortlists, recording, Gemini's casting session and callbacks
  voice.py             voicing with cache (Bulbul), fallback casting rules
  prism_cast.py        supporting-role casting (Sarvam Prism)
  remotion.py          the default editor: edit list → Remotion mix → mastering, chapters
  edl.py               edit decision list for Remotion
  mix.py, dsp.py       voice placement (space, distance, breaths, timing); fallback mixer
  credits.py           credit ledger
tools/shruti.py        the harness's command-line tool: plan, make, video (and audition, write, render)
tools/                 other tools (assemble, credits, bake-off, voice catalogue, sounds)
AGENTS.md              how a coding agent drives the harness
video/                 Remotion project: the editor (Edit), video, animation, thumbnail; brand.tsx holds the look
examples/postmaster/   the worked example: video, audio, acting-marked script, and the plan used by the web app
assets/                sound effects (Freesound CC0), voice catalogue
```

Development notes and design decisions: [PLAN.md](PLAN.md).

## Credits

Example story: Rabindranath Tagore, *Postmaster* (public domain). Sound effects: Freesound contributors, CC0 ([list](assets/freesound/CREDITS.md)). Voices: Sarvam Bulbul.

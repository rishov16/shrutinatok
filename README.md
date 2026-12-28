# Shruti Natok · শ্রুতি নাটক

**Any Bengali story, from a short story to a whole novel, turned into a directed, full-cast audio drama.**

Shruti Natok adapts a story the way a radio-drama company would. It understands the story, plans it as episodes and scenes sized to the length you want, lets you choose which part to produce, writes and directs each scene in one pass (true to the original, cued phrase by phrase), and voices every character with Sarvam's native Bengali voices. Remotion then edits and mixes it like a studio production, with music, real sound effects and a sense of space. Every drama comes as audio, and can also come as a video with captions.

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

<p align="center">
  <a href="docs/overview.png"><img src="docs/overview.png" width="880" alt="How it works, left to right: your story; 01 Plan (Sarvam Vision reads it, Gemini plans the scenes); you choose a section; 02 Write and direct (Gemini, every phrase cued); 03 Cast and sound (Bulbul auditions with Bimal as narrator, Gemini listens and calls voices back, then designs the sound); 04 Voice and edit (Sarvam Bulbul, Remotion); 05 Final check (code measures every line against Hindi and Odia references told by Sarvam storytellers; Gemini listens; notes go to sound, edit, voice or Bimal); the audio drama and a video"></a>
</p>

| Step | What happens |
|---|---|
| **Read** | Text, Word, PDF (up to 100 pages, read in batches of 20) or photos of pages. Scans are read with Bengali OCR, and the reading cost is shown first. |
| **Episodes** | Long stories are split by their own headings (পরিচ্ছেদ, অধ্যায়, পর্ব, numbered sections, "Chapter") or at paragraph breaks. Each part becomes an episode, and characters, voices and the story so far carry over from one episode to the next. |
| **Plan** | The story is understood and laid out before anything is written. You choose the total length; it is shared across the episodes, and each episode gets a story bible (tone, period, the characters and how each should sound) and a scene-by-scene outline sized to its share. The layout shows every scene with its length and the cost to write and to voice it. |
| **Choose** | You pick a section, a single scene or a whole episode, and press one button. Everything after that happens behind the scenes, and only that section is made, so you spend only on what you choose. |
| **Write and direct** | One agent, Gemini, writes each scene and directs it in the same pass. It thinks over the original passage first, then writes the scene in natural spoken (chalit) Bengali, keeping the original's events, order and key lines, and marks every phrase as it goes: an emotion (29 of them), an intensity (1-5), a pace (9 steps), a volume (9 steps), an expressiveness (8 steps), the pause before it and an acting note. Like a theatre director at rehearsal it cues almost word by word, splitting lines into up to ten phrases at breath groups, key words and every turn of feeling, with the occasional echo (a short phrase said again so it sinks in), and it places the scene's music and sound cues. Its prompt carries a director's nine-step method (arc, subtext, phrasing, echoes, contrast, build and release, continuity, the narrator as storyteller, physical states) and six worked example scenes; the code checks the examples against the rules they teach. If Gemini is unavailable, Sarvam 105B stands in: it plans with reasoning on, then writes with the whole output budget. The phrases are joined without the clips' silences, so a split line still sounds like one breath. |
| **Cast** | Behind the scenes, the first time a story is voiced, it is cast like a real production at auditions. The narrator is always Sarvam's Bimal, a deep storyteller's voice, so only the characters audition. Sarvam 105B, with reasoning on, writes one audition line per character, in character. Gemini first writes a casting brief for each character, the way a Kolkata radio director would (apparent age, register, timbre, diction, how the part should be played), then reads the notes on every voice in the catalogue (Sarvam's native Bengali voices and all of Bulbul v3's, minus Bimal and the voices other characters already hold) and picks who should audition: eight takes for a lead, five for a supporting role, three for a minor one, with pitch variants where age calls for it. Each candidate reads the line, and the brief is what the casting director listens for. Gemini, the casting director, listens to every take and scores its fit, naturalness and Bengali. Where no take is right yet, it calls a Sarvam voice back with notes (a new pitch, pace or expressiveness, or another voice), hears the new take next to the best so far, and repeats for up to four more rounds, until it is satisfied, before it casts every role. It describes what it hears in each take (age, pitch, timbre, any problem) before it scores, keeps 9 and 10 for a voice that is exactly right, and always tests its first choice for a lead role with at least one callback. Callbacks have their own spending cap, included in the cost shown before you make the section. The harness checks the choice: one voice per role, and Bimal's voice is reserved for the narrator. |
| **Sound** | The sound director (Gemini) listens to the whole library (eleven music tracks, five stings, twelve ambience loops) and reads the scene line by line with its acting marks and what the casting director heard in each voice. It refines the writer-director's cues into the scene's sound design: the music for each part and how loud, where it swells, crossfades or stops, the ambience, every one-shot sound and the rare sting, each anchored to a line. The plan is checked against the library before it is used. |
| **Voice** | Each role is voiced by the voice it won at the auditions, the same in every episode. Each line is voiced once and cached, so a change only pays for the lines that changed. |
| **Edit and mix** | Remotion is the editor. Every line, breath, sound and music cue becomes a track on its timeline, and the mixing runs as code: music drops under speech, swells between lines and fades, and ambience loops under each scene. Each voice is first placed in the scene's space (a room's echo, offstage lines muffled and distant), with timing that follows the emotion and a faint room tone. The result is mastered to broadcast loudness with a chapter marker per scene. A built-in Python mixer takes over if Remotion is not installed. |
| **Final check** | Bengali voices can carry less feeling than the best storytelling voices, so the final check has references in the two languages closest to Bengali that Sarvam voices: the whole section is translated by Gemini, with the scene's context, into Hindi and Odia, and performed by Sarvam's expressive storytellers Shubh (Hindi, dramatic stories) and Barsha (Odia, stories), numbered like the timeline. First, **code measures** every line of the Bengali and of both references: pitch range, pitch level, the pitch movement at the end, loudness and its variation, and speaking rate. Each line is described against its own speaker's usual delivery, so voices and languages can be compared; the references' shape, averaged, is the target. A Bengali line that is flatter or more overdone than the target is given new settings computed from the gap (pace for rate, loudness for loudness, expressiveness for pitch range), re-voiced and re-measured, at most twice. Code also compares each voice as a whole with the references, to catch a voice that is flat throughout. Then **the producer (Gemini) listens**: it hears the Hindi reference first, then the finished Bengali section, with the timeline and the measurements beside it, then listens to the finished Bengali section as the audience will, with the timeline beside it, compares each character's line with the feeling in the reference, and addresses each note to the agent who can fix it: the sound director (a cue's level, a different sound, a cue removed or added), the editor (the pause before a line), the voice (a retake with new acting) or the narrator: where a character's voice cannot carry the feeling a moment needs, Bimal tells that moment instead, and the character's line is replaced by a narration line in the story's spoken Bengali (a flat "তুই সারারাত জেগে বসে রইলি?" becomes "ঘুম ভেঙে পোস্টমাস্টার রতনকে জিজ্ঞেস করলেন, সে কি সারারাত জেগে বসে ছিল?"). Every voice note also carries the narration the narrator would use, and a line that has already been retaken once and is flagged again goes to Bimal instead of a third take. Retakes and narration lines share ₹0.50 a section. The notes are applied to the score and Remotion edits again; up to two rounds, then the section is delivered. |

## The agents

Shruti Natok works like a radio-drama company. A producer (code) runs the company for each section: it hands the work from agent to agent, and every agent reads and edits the same score, one file per scene holding its lines, acting marks and sound cues. The listening agents (Gemini) hear real audio: the casting director hears the auditions, the sound director hears the library, and the final check hears the finished mix.

<p align="center">
  <a href="docs/agents_map.png"><img src="docs/agents_map.png" width="880" alt="The full map of Shruti Natok's agents: for each stage (you, planning, writers' room, casting, studio), every agent with its model, what it does, the prompt and code techniques it uses, its cost, and the loops between agents"></a>
</p>
<p align="center"><sub>The full map, with every agent's model, prompt and code techniques, loops and costs. Open it at full size for the detail.</sub></p>

| Agent | Model | Listens to | Decides | Runs | Sarvam credits |
|---|---|---|---|---|---|
| Reader | Sarvam Vision | | The text of scanned pages | Once per story | ₹0.50 a page (text and Word are free) |
| Planner | Gemini | | Story bible, characters and how they should sound, scenes sized to the length | Once per story | No Sarvam credits |
| Writer-director | Gemini | | Each scene's lines from the original, every phrase's performance, and the sound cues, in one pass | Each new scene | No Sarvam credits |
| Casting director | Gemini, with Sarvam Bulbul auditions | A casting brief per character, the whole voice catalogue, every audition take | Picks the candidates; one voice per role; calls voices back with new pitch, pace or expressiveness | First section of a story | About ₹1.40 a lead, ₹0.90 a supporting role; callbacks at most half again |
| Sound director | Gemini | The music, stings and ambience library | The scene's music, ambience, effects and stings, line by line | Each scene, once | None |
| Voice | Sarvam Bulbul | | Records every line in its cast voice, cached | Each section | ₹2 per 1,000 characters (v4), ₹3 (v3) |
| Editor and mixer | Remotion | | Places, mixes and masters everything from the edit list | Each section and each fix | None |
| Measured check | Code, with Hindi and Odia references (Gemini translates, Sarvam's Shubh and Barsha perform) | Every line's pitch, loudness and rate | Which lines are flatter or more overdone than the references; their new settings | Each section, before the final check | The references, about ₹2.50 a language a section, once; re-voicing within ₹0.50 |
| Final check | Gemini | The Hindi reference, then the finished section, with the measurements | Ready, or notes to the sound director, editor or voice, or a line handed to the narrator | Up to two rounds | Retakes and narration, within the same ₹0.50 |

### Settings you can change

| Setting | Now | Where | Raising it |
|---|---|---|---|
| Takes per role at auditions | lead 8, supporting 5, minor 3 | `TAKES` in [drama/auditions.py](drama/auditions.py) | More voices heard; costs more at the first section |
| Callbacks per role, per round | 2 | `CALLBACKS_PER_ROLE` in [drama/auditions.py](drama/auditions.py) | Finer casting; more takes |
| Callback rounds | 4 | `ROUNDS` in [drama/auditions.py](drama/auditions.py) | More chances to get a voice right |
| Callback budget | half the first hearing | `CALLBACK_SHARE` in [drama/plan.py](drama/plan.py) | Lets the casting director call back more |
| Retake and narration budget per section | ₹0.50 | `RETAKE_BUDGET` in [drama/producer.py](drama/producer.py) | More lines re-acted after the final check |
| Final-check rounds | 2 | `FIX_ROUNDS` in [drama/producer.py](drama/producer.py) | More polish; each round is a Remotion edit (free) and a Gemini listen |
| Notes per round | 8 | `MAX_NOTES` in [drama/producer.py](drama/producer.py) | More changes per round |
| References | Hindi (Shubh) and Odia (Barsha) | `REFERENCE` in [drama/producer.py](drama/producer.py); `LANGS` in [drama/reference.py](drama/reference.py) | Another language (Marathi has storytellers too) averages out each language's habits; each costs about ₹2.50 a section |
| Measured thresholds | a gap of 0.8 deviations is flat, 1.2 overdone; two re-voicings | `FLAT`, `OVER` in [drama/prosody.py](drama/prosody.py); `MEASURED_TRIES` in [drama/producer.py](drama/producer.py) | Lower thresholds fix more lines and spend more |
| Phrases per line | 10 | `MAX_PHRASES` in [drama/performance.py](drama/performance.py) | Finer acting inside long lines; each phrase is voiced on its own |
| Acting scales | 9 paces, 9 volumes, 8 expressiveness steps | `PACE`, `VOLUME`, `EXPRESSION` in [drama/performance.py](drama/performance.py) | Each step's number is what Bulbul receives |
| Emotions | 29 | `EMOTIONS` in [drama/directions.py](drama/directions.py) | Each new one needs a family for the mixer and a base delivery in [drama/voice.py](drama/voice.py) |
| Sound library | 11 music tracks, 5 stings, 12 ambience loops, 22 effects | [drama/directions.py](drama/directions.py), [assets/](assets/) | More choice for the sound director; music is the thinnest part today |

## Built with

| | Used for |
|---|---|
| **Sarvam Vision** (Document AI) | Reading uploads, including scanned Bengali pages |
| **Sarvam 105B** (Token Factory), reasoning on | The audition lines; standby writer-director and planner when Gemini is unavailable |
| **Sarvam Token Factory: GLM 5.3** | Last standby planner |
| **Sarvam Bulbul** (v4 native Bengali voices, v3) | Every voice in the drama, and the Hindi and Odia reference storytellers (Shubh, Barsha, v4) |
| **Sarvam Translate** (Mayura) | Standby translator for the Hindi and Odia references |
| **Sarvam Prism** (Decisions API) | Choosing voices for supporting roles in the first casting flow, before auditions |
| **Sarvam Saaras** (speech-to-text) | Checking how clearly each voice speaks Bengali |
| **Sarvam Voice Agents** | An experiment in improvised rehearsal ([tools/rehearse.py](tools/rehearse.py)) |
| Gemini | Planning the story, writing and directing every scene, and translating the references; and the listening agents: the casting director, the sound director and the final check |
| Remotion | The editor and mixer for every drama, the video, and the animation above |
| Freesound (CC0), ffmpeg, Gradio | Sound effects, audio processing, the web app |

The videos, the web app and the diagram follow Sarvam AI's visual language: Sarvam's colour palette, an orange sun with an indigo halo, light display type and pill-shaped controls. Free fonts (Instrument Sans, Figtree, DM Mono, Anek Bangla, Hind Siliguri) stand in for Sarvam's licensed typefaces, and Sarvam's logos are not used.

## What we learned

- **The writer must read the original.** Writing from a summary invented family members and backstory. With the source text in the prompt, the scenes became faithful to Tagore.
- **Choosing the model.** Seven Token Factory models were compared on *Postmaster* ([tools/bakeoff.py](tools/bakeoff.py)). GLM 5.3 won that first comparison. Scenes are now written and directed in one pass by one agent instead of a writer, a checker and a separate director. Sarvam 105B was tried for it with reasoning on, but its thinking filled the whole 4,096-token output limit and left no room for the script; Gemini, with room to think and write, now plans and writes, and Sarvam 105B stands by.
- **Native Bengali voices win.** A Bengali listener preferred Sarvam's three native personas (Arnab, Roopa and Bimal) to every general voice. They are always in the running, with pitch variants, but a single listener's ear is not the only test: the casting director now hears eight voices for a lead, chosen against a written brief, instead of a fixed four.
- **Acting marks changed everything.** Bulbul takes no written directions, so the director's notes are translated into pace, loudness and expressiveness, phrase splits and performance words. Pitch is never shifted: in a side-by-side test, pitch shifts made questions fall flat.
- **Every rupee is tracked.** Paid steps show their cost before they run, chapters are processed one at a time, and only changed lines are voiced again ([tools/credits.py](tools/credits.py)).

## Quick start

Requires Python 3.10 or later, ffmpeg and Node.js (for Remotion and the web app).

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
echo "SARVAM_API_KEY=..." > .env && echo "GEMINI_API_KEY=..." >> .env
.venv/bin/python tools/make_sounds.py            # the synthesized music and sound pack
(cd video && npm install)                        # Remotion, the editor
.venv/bin/uvicorn api:app --port 8000            # the API
(cd web && npm install && NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev)   # the web app, http://localhost:3000
```

In the web app: upload a story (text, Word, PDF or photos of pages) or paste it. It is read, and you are offered lengths that suit it, never more than 60 minutes and at least five minutes an episode. Press **Plan the drama** and the story is planned into episodes and scenes, each with its length and cost. Choose an episode and press **Make this episode**: behind the scenes it is written and directed, cast (the first time), given its sound design, voiced, edited in Remotion and checked by ear, then it plays on the page.

## Deploy: a public demo on Vercel and Hugging Face

The web app (`web/`, Next.js) runs on Vercel; the pipeline runs as an API on a Hugging Face Space, because a section takes minutes and needs ffmpeg, Remotion's headless browser and disk, which Vercel's short functions do not offer.

1. **The API, on a Hugging Face Space.** Create a Space with the Docker SDK, push this repository to it with [deploy/huggingface-space-README.md](deploy/huggingface-space-README.md) as its `README.md` (the Space settings), and add the secrets `SARVAM_API_KEY` and `GEMINI_API_KEY`. Set `ALLOWED_ORIGINS` to the Vercel site's address. The [Dockerfile](Dockerfile) installs ffmpeg, Node.js, Remotion and its browser, and makes the sound pack.
2. **The web app, on Vercel.** Import the repository, set the root directory to `web`, and set `NEXT_PUBLIC_API_URL` to the Space's address (`https://<user>-<space>.hf.space`).

Public runs are paid from your credits, so they are capped: a visitor may spend at most `PUBLIC_VISITOR_RS` a day (default ₹25, about one ten-minute episode) and everyone together `PUBLIC_DAILY_RS` (default ₹60). Planning is free; reading scanned pages and making episodes count against the caps, and the cost is shown before anything runs. Long jobs run one at a time. A Space's disk is not permanent: projects made there last until it restarts.

The older Gradio app (`app.py`) still runs locally with `.venv/bin/python app.py`.

From the command line, for a story saved as `out/mystory/story.txt`:

```bash
.venv/bin/python tools/write.py out/mystory               # a short story, or chapter 1 of a long one
.venv/bin/python tools/write.py out/mystory --chapter 2   # another chapter (or --all)
.venv/bin/python tools/render.py out/mystory/ch02        # voices (cost shown first) and mix
.venv/bin/python tools/assemble.py out/mystory           # join chapters, one marker per chapter
.venv/bin/python tools/credits.py                        # credits spent and left
```

The video and the visual timeline:

```bash
cd video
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
api.py                 the web API: upload, durations, planning into episodes, making an episode, capped public spending
web/                   the web app (Next.js, for Vercel)
Dockerfile             the API's container, for Hugging Face Spaces
app.py                 the earlier Gradio app (local)
drama/
  ingest.py            reading uploads (Sarvam Vision), long PDFs in batches
  chapters.py          splitting stories into episodes
  plan.py              planning to a length; the producer that runs every agent for a section
  bible.py             story bible per chapter (Gemini; Sarvam 105B and GLM 5.3 stand by)
  writer_director.py   the writer-director: one pass that writes and directs each scene (Gemini; Sarvam 105B stands by)
  script.py            the screenplay format with per-phrase marks, source rules, cleanup
  performance.py       acting scales, the worked examples, phrasing checks, continuity
  director.py          earlier casting and review helpers
  auditions.py         the casting director: auditions, callbacks, the cast (Gemini)
  sound.py             the sound director: music, ambience and effects by listening (Gemini)
  producer.py          the final check: listens to the mix, sends notes, applies them (Gemini)
  voice.py             voicing with cache (Bulbul), fallback casting rules
  prism_cast.py        supporting-role casting (Sarvam Prism)
  remotion.py          the default editor: edit list → Remotion mix → mastering, chapters
  edl.py               edit decision list for Remotion
  mix.py, dsp.py       voice placement (space, distance, breaths, timing); fallback mixer
  credits.py           credit ledger
tools/shruti.py        the harness's command-line tool: plan, make, video (and audition, write, render)
tools/                 other tools (assemble, credits, bake-off, voice catalogue, sounds)
AGENTS.md              how a coding agent drives the harness
video/                 Remotion project: the editor (Edit), video, animation, thumbnail, the agents map; brand.tsx holds the look
docs/overview.png      the How-it-works picture (rendered from video/src/PipelineOverview.tsx)
docs/agents_map.png    the full agents map (rendered from video/src/PipelineMap.tsx)
examples/postmaster/   the worked example: video, audio, acting-marked script, and the plan used by the web app
assets/                sound effects (Freesound CC0), voice catalogue
```

Development notes and design decisions: [PLAN.md](PLAN.md).

## Credits

Example story: Rabindranath Tagore, *Postmaster* (public domain). Sound effects: Freesound contributors, CC0 ([list](assets/freesound/CREDITS.md)). Voices: Sarvam Bulbul.

The Sarvam, Gemini and Remotion logos in the diagrams are trademarks of their owners, shown as published to credit what Shruti Natok is built with.

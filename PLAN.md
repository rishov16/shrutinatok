> **Development notes.** This is the working plan from the first days of the project. Several details have since changed (for example, scenes are now written by GLM 5.3 from the original text, stories of any length are split into chapters, and an acting pass directs every line). The [README](README.md) describes the current system.

# Shruti Natok: development notes (working title: Golpo Natok)

Upload a Bengali story (text, Word, PDF or scanned pages) and get back a full-cast audio drama: a narrator, a distinct voice for each character, background music that follows the mood, and sound effects. The style is inspired by Bengali audio-story shows like *Goppo Mirer Thek*.

## What the example does, and what we copy

The reference ("Wool-er Knata" by Narayan Sanyal, on Mir Afsar Ali's channel) is a narrator-led drama:
- The **narrator** reads the descriptive prose and holds the story together.
- **Actors** voice the dialogue, one voice per character.
- A **music bed** follows the mood (suspense, sadness, calm) and drops in volume under the voices.
- **Sound effects** set the scene (rain, footsteps, a door, night insects).
- A **signature intro and outro**.

We copy the format, not the content. Narayan Sanyal died in 2005, so his stories are still under copyright. Our demos use public-domain classics instead (see "Demo stories" below).

## How it works

```
 upload ─► 1. Ingest ─► 2. Understand ─► 3. Write the drama ─► 4. Review/edit ─► 5. Cast ─► 6. Voice ─► 7. Mix ─► MP3
          (Doc AI for   (whole story:    (scene by scene:       (user tweaks      (Bulbul    (Bulbul,   (ffmpeg follows
           scans)        story bible)     dialogue + directions) script, free)     voices)    cached)    the directions)
```

The script is **not verbatim**. The app reads the whole story, understands it, and writes a new radio drama from it, the way a scriptwriter adapts a book. Plot, characters, key moments and the ending stay faithful. Scenes, dialogue, narration and pacing are rewritten for the ear.

| Step | What happens | Sarvam product |
|---|---|---|
| 1. Ingest | `.txt` and pasted text are used as-is. `.docx` and PDFs (text or scanned) and photos go to Document AI Parse with `language="bn-IN"`. | **Sarvam Vision (Doc AI)** |
| 2. Understand | One call with the **whole story** (GLM 5.3 on Sarvam's Token Factory; sarvam-105b with a strict schema as the fallback). It returns a **story bible**: genre and tone, setting and period, a synopsis, the characters (age, gender, personality, how they speak, a voice description), and a **scene outline**. Each scene has its dramatic purpose, location, time of day, mood, and the turning point it must hit. The total length is set by the user's chosen duration. | **Token Factory: GLM 5.3** |
| 3. Write the drama | One call **per scene** (so each stays under the 4,096 output-token limit). Each call gets the story bible and the previous scene's ending. The output is a **cue sheet**: dialogue in spoken (*chalit*) Bengali, minimal narration that sets the scene and carries the story, and **directions** for music, sound effects, pauses and delivery. Classic texts written in formal *sadhu bhasha* are turned into natural spoken Bengali. | **Token Factory: GLM 5.3** (DeepSeek V4.1 Flash as fallback) |
| 4. Review | The user sees the script with its directions and the cast, and can edit lines, move cues or swap voices before any audio is made. Nothing has cost much so far. | none |
| 5. Cast | Each character is matched to a Bulbul voice using the bible's voice description. The narrator gets the persona that fits the genre (`bimal_bn_suspense` for thrillers and ghost stories). Characters who would sound alike are separated with `pitch` and `pace`. | **Bulbul** |
| 6. Voice | One TTS call per line. Each line's emotion (whisper, angry, scared, tender…) maps to `pace`, `pitch`, `loudness` and `temperature`. Clips are cached by a hash, so an edit only re-renders the lines that changed. | **Bulbul v4 Flash / v3** |
| 7. Mix | ffmpeg plays the cue sheet like a director. Music starts, swells, ducks under voices and fades where the script says. Ambient loops run under a scene, one-shot SFX land on their cue, and pauses and scene transitions are timed. Then it normalizes loudness and exports an MP3 with chapter markers. | none |

## The cue sheet: script plus directions

The script is written in a compact screenplay format: one item per line. People can read and edit it in the review step, and `drama/script.py` parses it into events that the mixer runs from top to bottom. (We tried strict JSON first. The model got stuck generating whitespace, and the screenplay format uses far fewer tokens.)

```
[MUSIC start eerie full 2000]
[SFX loop night_insects low]
NARRATOR (hushed): সেই রাতে প্রাসাদের নিস্তব্ধতা যেন নিঃশ্বাস ফেলছিল।
[PAUSE 1200]
[SFX once anklet_bells mid]
BABU (whisper): কে? কে ওখানে?
[MUSIC sting suspense_hit]
MEHER_ALI (distant): তফাৎ যাও! সব ঝুট হ্যায়!
[MUSIC swell full 2000]
[MUSIC fade_out 4000]
[SFX stop night_insects 2000]
```

The code also cleans up after the model: unknown speakers become the narrator, duplicate lines are dropped, a sound can't be repeated back to back, each one-shot sound plays at most twice per scene, near-miss names are mapped to real ones ("wind_howl" becomes "wind"), and every scene ends with the music fading and loops stopping. Scenes are written with reasoning off: with reasoning on, the model spent the whole 4,096-token output budget thinking.

**Direction vocabulary.** The writer can only use these, so the mixer can always perform them:
- **music:** `start` (track, level, fade-in), `swell`, `duck` / `unduck`, `sting` (short hit), `crossfade` (to another track), `fade_out`, `stop`
- **sfx:** `once`, `loop`, `stop` (with fade)
- **line:** speaker, text and one emotion from a fixed list (neutral, hushed, whisper, scared, angry, shout, tender, sad, laughing, sly, distant)
- **pause:** milliseconds (silence, or music alone)
- **levels:** `bed` (under voices), `low`, `mid`, `full` (music alone, between lines)

Music automatically ducks under any spoken line, so the writer never has to manage that.

### Stretch features (if time allows; each adds a Sarvam product)
- **Narrate in your own voice:** record 10–15 seconds and Instant Voice Cloning (supports Bengali) makes you the narrator. Consent checkbox required.
- **Automatic quality check:** Saaras speech-to-text transcribes each generated clip and flags lines that don't match the script (garbled or skipped words) for re-render.
- **English synopsis or subtitles** with Sarvam Translate, for listeners who don't read Bengali.

## Limits for uploads

Since the script is rewritten, the drama's length no longer depends on the story's length. **The user picks a duration and that sets the cost.** The input limit only has to fit the understanding step.

| Limit | Value | Why |
|---|---|---|
| Pages | 20 | That's one Document AI Parse request, so there's no splitting or stitching. |
| Story length | 40,000 Bengali characters (a long short story or one novella chapter) | Fits easily in one `sarvam-105b` call for the understanding step |
| Drama length | 5, 10 or 15 minutes (the user chooses) | Sets the scene count and the cost: about ₹10, ₹20 or ₹30 of TTS |
| File size | 20 MB | Well under the Doc AI limit, and enough for phone scans |
| File types | .txt, .docx, .pdf, .jpg, .png, or pasted text | All handled by step 1 |
| Rights | "This story is public domain or I have the rights" checkbox | Needed for a public demo |

Longer stories are rejected with a message to upload one chapter. A per-day render cap on the public deployment protects the credits.

## Credit budget (1,000 hackathon credits)

Pricing is from the Sarvam docs; I'm assuming 1 credit = ₹1, which needs checking on the dashboard.
- Bulbul v4 Flash: ₹2 per 1,000 characters. A 15-minute drama is about 12,000–15,000 spoken characters, so about ₹30.
- sarvam-105b: ₹10 per 1M input tokens and ₹25 per 1M output tokens. The understanding call plus 6–10 scene calls is about ₹1–2 per story.
- Doc AI Parse: ₹0.50 per page.
- **That's roughly 25–30 full dramas, minus testing.** The cache and the review step keep this from going to waste.

## Music and sound effects

Sarvam doesn't generate music, so we bundle a small library of royalty-free tracks with licenses that allow redistribution (Pixabay Audio, Freesound CC0). Each file gets a fixed tag, and the script step can only choose from those tags:
- **Music moods:** intro theme, suspense, eerie, melancholy, romantic, pastoral/village, tense chase, warm resolution
- **SFX:** rain, thunder, wind, night insects, footsteps, door creak, knock, temple bell, conch, train, river, crowd, clock

Credits go in `assets/CREDITS.md`.

## Demo stories (public domain in India: author died 60+ years ago)
- Rabindranath Tagore (d. 1941): **"Kshudhita Pashan"** (ghost story, very atmospheric), "Monihara" (ghost), "Postmaster", "Kabuliwala"
- Trailokyanath Mukhopadhyay (d. 1919): comic ghost tales
- Upendrakishore Ray Chowdhury (d. 1915): folk tales, including the original Goopy–Bagha story
- Sarat Chandra Chattopadhyay (d. 1938): "Mahesh"

Bengali text for these is on Bengali Wikisource.

## App and deployment
- **Gradio** web app: Upload and pick a duration, then see the story bible and outline, then the editable script with its directions and the cast, then Render with a progress bar, then a player and download.
- Deploy free on **Hugging Face Spaces**, which gives the live link for leaderboard updates. The API key is kept as a Space secret.

## Code layout
```
app.py            Gradio UI
drama/ingest.py   text / docx / pdf / image → Bengali text (Doc AI)
drama/bible.py    whole story → story bible + scene outline (sarvam-105b)
drama/script.py   bible + outline → cue sheet per scene (sarvam-105b, structured output)
drama/cast.py     characters → voices
drama/voice.py    lines → cached audio clips (Bulbul)
drama/mix.py      cue sheet + clips + music + SFX → MP3 (ffmpeg)
assets/music, assets/sfx, assets/CREDITS.md
```

## Day-by-day (the hackathon ends 12 AM IST Dec 30)

| Day | Build | Post idea |
|---|---|---|
| **Dec 25** | Public repo. Voice audition (one Bengali line per speaker, about ₹10). Ingest. Story bible and scene outline. First scene's cue sheet, voiced without music. | "Day 1: AI read a Tagore ghost story and wrote a radio drama from it" + script excerpt |
| **Dec 26** | Music and SFX library, a mixer that performs the cue sheet (fades, ducking, stings, loops), casting, TTS cache, full drama render | Before and after: raw voices vs. the directed scene |
| **Dec 27** | Gradio UI (upload, editable script, render, player), limits, progress | Screen recording of the upload-to-drama flow |
| **Dec 28** | Deploy to HF Spaces. Stretch: own-voice narrator, Saaras quality check. Intro and outro. | Live link plus "narrate in your own voice" |
| **Dec 29** | Two or three finished demo dramas, README, demo video, feedback form, final submission | The finished drama |

Commit, send a leaderboard update and post every day.

## Model choice (bake-off, Dec 25)

Seven Token Factory models wrote the story bible and the same farewell scene from Tagore's *Postmaster* (`tools/bakeoff.py`). **GLM 5.3** understood the story most deeply and wrote the most natural, faithful Bengali with the most tasteful directions, so it does both jobs. DeepSeek V4.1 Flash (interactive) was a close second and is the fallback writer. Gemma 4 was fluent but missed emotional beats. sarvam-105b drifted off the scene's beats. GLM 5.3 Flash and Qwen 3.8 made grammar errors. Notes on thinking settings: GLM 5.3 thinks for about 1,400 tokens by default but `reasoning_effort="low"` gives zero; it rejects `"none"`.

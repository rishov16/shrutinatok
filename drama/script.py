"""Step 3: write each scene as a dramatized cue sheet (dialogue + directions).

Scenes are written in a compact screenplay format that is easy for the model to
write and for people to edit in the review step:

    [MUSIC start eerie full 2000]
    [SFX loop rain low]
    NARRATOR (hushed): সেই রাতে...
    RAMU (scared): কে? কে ওখানে?
    [SFX once anklet_bells mid]
    [PAUSE 1500]
    [MUSIC sting suspense_hit]
    [MUSIC fade_out 4000]

parse() turns it into events for the mixer; to_text() turns events back into it.
"""
import json
import re

from . import directions as d
from .llm import ask_text

MAX_ONE_SHOT_USES = 2  # per sound, per scene
# Scene writer, chosen in a bake-off on a real Tagore story (tools/bakeoff.py, 2026-12-25):
# GLM 5.3 wrote the most natural, faithful Bengali and the most tasteful directions.
WRITER_MODEL = "glm5.3"
FALLBACK_WRITER = "deepseekv4.1-flash-1017-interactive"

SYSTEM = f"""You are the head writer and director of a celebrated Bengali radio-drama show. \
You write one scene at a time as a SCRIPT WITH SOUND DIRECTIONS that the sound engineer performs exactly.

WRITING
- Dramatize, do not read the book aloud. Characters speak natural, colloquial spoken Bengali \
(চলিত ভাষা), true to their age, class, period and personality. Convert সাধু ভাষা to চলিত.
- Narration is short, vivid and atmospheric, and only where the listener needs it: setting the scene, \
time jumps, inner feelings that cannot be spoken. Most of the scene should be dialogue.
- Characters only say words a person would actually say out loud. NEVER put actions or descriptions \
in a character's mouth ("রামু দৌড়ে পালায়" is narration, not dialogue). Show actions through \
sound effects, or a short narrator line.
- Never repeat a line or a sentence.
- Write for voices that cannot take direction: the emotion must be readable from the words alone. \
Short sentences at emotional peaks, real questions, feelings shown in the wording (a hesitation, a \
repeated word, an exclamation), not only in the emotion tag.
- Let dialogue breathe like real talk: an occasional small filler or reaction (হুম…, আচ্ছা, ওমা, \
বইকি), a sentence trailing off, a gentle interruption, and the address words people of that place \
use at the end of a line (গো, রে, গা). Sparingly: at most one in three lines.
- Family-friendly: no profanity or vulgar slang, even for rough characters.
- Period-true words: no modern or English words in a story set in the past (no রেডি, ওকে, টেনশন); use what people of that time and place said.
- Write for the voice, not the page: short sentences; commas and "…" where a speaker breathes or hesitates; questions end with "?" so the voice rises; put a [PAUSE] after a line that lands an emotional blow before the next line.
- A call across a distance (calling someone from another room or the courtyard) is emotion shout or distant, never hushed.
- Let listeners understand who is speaking: characters use each other's names naturally.
- Give every line the emotion it is really played with; "neutral" should be rare.
- Keep each line under 400 characters. Bengali script only (no English words unless the character \
would really say them). Write numbers as Bengali words.
- Hit every beat in the outline, in order, and end the scene on a hook.

FORMAT (one item per line; besides the "#" source notes at the top: no headings, no markdown, no explanations)
  SPEAKER (emotion): Bengali text          SPEAKER is NARRATOR or a character id in capitals
  [MUSIC start <track> <level> <fade_ms>]
  [MUSIC crossfade <track> <level> <fade_ms>]
  [MUSIC swell <level> <ms>]               music-only moment between lines
  [MUSIC sting <sting>]                    short hit on a reveal or shock
  [MUSIC fade_out <ms>]   [MUSIC stop]     stop = sudden dead silence before a shock
  [SFX loop <ambience> <level>]            keeps running under the scene
  [SFX once <sound> <level>]               a single sound, exactly where it happens
  [SFX stop <ambience> <fade_ms>]
  [PAUSE <ms>]                             silence or music alone, 300-4000
Levels: bed (under voices), low, mid, full.

DIRECTING
- Open the scene by establishing it in sound (music and/or ambience) BEFORE the first line.
- Music is automatically lowered under every spoken line.
- The sound design tells the story too: one-shot SFX whenever the action makes a sound (footsteps, \
a knock, anklet bells, thunder), only at moments that matter (roughly one per 3-4 lines, never the \
same sound twice in a row); the music changing at the turning point; 1-2 stings on reveals or \
shocks; pauses to build suspense; at the end, the music fading out and loops stopping.
- intro_theme is only for the very start of the first scene. comic_hit is only for comedy.
- Match the music to the story's genre and the scene's mood; never chase music in a quiet, sad scene.

EXAMPLE (a different story; copy the format and the density of directions, not the words):
[MUSIC start pastoral full 2000]
[SFX loop village_morning low]
NARRATOR (tender): পোস্টমাস্টারের প্রথম কাজ উলাপুর গ্রামে। কলকাতার ছেলে, এই অজ পাড়াগাঁয়ে এসে যেন জলের মাছ ডাঙায় উঠেছে।
[MUSIC crossfade melancholy bed 3000]
POSTMASTER (weary): রতন! ও রতন!
[SFX once footsteps_gravel mid]
RATAN (excited): দাদাবাবু, ডাকছিলে?
POSTMASTER (weary): উনুনটা ধরা তো। আর শোন, তোর মায়ের কথা মনে পড়ে?
RATAN (tender): একটু একটু পড়ে, দাদাবাবু। বাবা আমাকে মায়ের চেয়ে বেশি ভালোবাসতেন।
[SFX once thunder full]
[PAUSE 1500]
RATAN (scared): দাদাবাবু! তোমার গা যে জ্বরে পুড়ে যাচ্ছে!
[MUSIC sting sad_chord]
[MUSIC swell full 2000]
[MUSIC fade_out 4000]
[SFX stop village_morning 2000]

Allowed music tracks: {", ".join(d.MUSIC_TRACKS)}
Allowed stings: {", ".join(d.STINGS)}
Allowed ambience loops: {", ".join(d.SFX_LOOPS)}
Allowed one-shot sounds: {", ".join(d.SFX_ONCE)}
Allowed emotions: {", ".join(d.EMOTIONS)}"""

LINE_RE = re.compile(r"^\s*\**([A-Za-z][A-Za-z0-9_ ]*?)\**\s*(?:\(([^)]*)\))?\s*[:：]\s*(.+)$")
PHRASE_RE = re.compile(r"^\s*\+\s*(?:\(([^)]*)\))?\s*[:：]?\s*(.+)$")   # "+ (marks): next phrase of the line"
CUE_RE = re.compile(r"^\s*\[\s*(MUSIC|SFX|PAUSE)\b([^\]]*)\]\s*$", re.I)
ALL_NAMES = set(d.MUSIC_TRACKS + d.STINGS + d.SFX_LOOPS + d.SFX_ONCE)
# Near-miss words the model invents, mapped to the allowed vocabulary.
ALIASES = {
    "faint": "low", "soft": "low", "quiet": "low", "medium": "mid", "loud": "full", "high": "full",
    "wind_howl": "wind", "howling_wind": "wind", "storm": "heavy_rain", "crickets": "night_insects",
    "footsteps": "footsteps_wood", "knock": "door_knock", "bell": "temple_bell", "anklets": "anklet_bells",
    "fade": "fade_out", "fadeout": "fade_out",
}
EMOTION_ALIASES = {
    "reflective": "tender", "nostalgic": "tender", "gentle": "tender", "calm": "neutral",
    "suspicious": "sly", "mocking": "sly", "fearful": "scared", "terrified": "scared",
    "nervous": "anxious", "furious": "angry", "shouting": "shout", "crying": "sad", "sorrowful": "sad",
    "happy": "joyful", "tired": "weary", "worried": "anxious", "begging": "pleading", "sheepish": "shy",
    "playful": "teasing", "fond": "tender", "yearning": "longing", "ill": "feverish", "sick": "feverish", "soft": "hushed", "quiet": "hushed",
    "mysterious": "hushed", "eerie": "hushed", "echoing": "distant", "far": "distant",
}


def parse(text: str) -> list[dict]:
    """Screenplay text -> raw events (validated later by clean_events)."""
    events = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = CUE_RE.match(line)
        if m:
            kind, args = m.group(1).lower(), m.group(2).split()
            if kind == "pause":
                ms = next((int(a) for a in args if a.isdigit()), 1000)
                events.append({"type": "pause", "ms": ms})
                continue
            ev = {"type": kind}
            for a in args:
                al = ALIASES.get(a.lower(), a.lower())
                if al.isdigit():
                    ev["ms"] = int(al)
                elif al in d.LEVELS:
                    ev["level"] = al
                elif al in ALL_NAMES:
                    ev["name"] = al
                elif al in d.MUSIC_ACTIONS + d.SFX_ACTIONS:
                    ev["action"] = al
            events.append(ev)
            continue
        m = PHRASE_RE.match(line)
        if m and events and any(e["type"] == "line" for e in events):
            prev = next(e for e in reversed(events) if e["type"] == "line")
            ev = {"type": "line", "speaker": prev["speaker"], "emotion": prev.get("emotion", "neutral"),
                  "text": m.group(2).strip(), "phrase": prev.get("phrase", 0) + 1}
            _read_marks(ev, m.group(1) or "")
            events.append(ev)
            continue
        m = LINE_RE.match(line)
        if m:
            speaker = m.group(1).strip().lower().replace(" ", "_")
            ev = {"type": "line", "speaker": speaker, "emotion": "neutral", "text": m.group(3).strip()}
            _read_marks(ev, m.group(2) or "")
            events.append(ev)
    return events


def _read_marks(ev: dict, inside: str) -> None:
    """(sad · slow · soft · expressive · pause 600 · "note") -> emotion, perf, pause_before, note."""
    from .performance import EXPRESSION, PACE, VOLUME
    note = re.search(r'"([^"]*)"', inside)
    if note:
        ev["note"] = note.group(1)
        inside = inside.replace(note.group(0), "")
    parts = [p.strip().lower() for p in re.split(r"[·,;|]", inside) if p.strip()]
    marks = {}
    for i, p in enumerate(parts):
        if i == 0 and (p in d.EMOTIONS or p in EMOTION_ALIASES
                       or (p not in PACE and p not in VOLUME and p not in EXPRESSION)):
            ev["emotion"] = EMOTION_ALIASES.get(p, p)  # the first mark is the emotion ("shout" too)
        elif p in PACE:
            marks["pace"] = p
        elif p in VOLUME:
            marks["volume"] = p
        elif p in EXPRESSION:
            marks["expressiveness"] = p
        elif p.startswith("pause"):
            ev["pause_before"] = min(2500, int(re.sub(r"\D", "", p) or 0))
        elif re.fullmatch(r"i\s*[1-5]", p):
            ev["intensity"] = int(p[-1])
        elif p in ("turn", "turn yes"):
            ev["turn"] = True
    if marks:
        from .performance import _perf
        ev["marks"] = marks
        ev["perf"] = _perf({"pace": marks.get("pace"), "volume": marks.get("volume"),
                            "expressiveness": marks.get("expressiveness"), "intensity": ev.get("intensity", 3)})


def to_text(events: list[dict]) -> str:
    """Events -> screenplay text (for the review/edit step)."""
    out = []
    for e in events:
        t = e["type"]
        if t == "line":
            mk = e.get("marks", {})
            bits = [e.get("emotion", "neutral")] + [mk[k] for k in ("pace", "volume", "expressiveness") if mk.get(k)]
            if e.get("pause_before"):
                bits.append(f"pause {e['pause_before']}")
            if e.get("note"):
                bits.append(f'"{e["note"]}"')
            out.append(f"{e['speaker'].upper()} ({' · '.join(bits)}): {e['text']}")
        elif t == "pause":
            out.append(f"[PAUSE {e.get('ms', 1000)}]")
        else:
            parts = [t.upper(), e.get("action", ""), e.get("name", ""), e.get("level", ""),
                     str(e["ms"]) if e.get("ms") else ""]
            out.append("[" + " ".join(p for p in parts if p) + "]")
    return "\n".join(out)


def _scene_chars(bible: dict) -> int:
    seconds = bible.get("minutes", 10) * 60 / max(len(bible["scenes"]), 1)
    return int(seconds * 0.8 * d.CHARS_PER_SECOND)  # ~80% of the time is speech


SOURCE_RULES = """FIDELITY TO THE ORIGINAL (most important):
- The ORIGINAL STORY above is the source. This scene dramatizes only the part of it that the scene \
outline covers. Follow that passage: the same events, in the same order, with the same details \
(places, objects, what each person does and feels). Do not invent events, names, backstory or \
relationships the original doesn't have, and do not move events between scenes.
- Where the original has dialogue, USE IT: keep its words, only converted to spoken chalit Bengali. \
Where it only describes a conversation, write the lines it implies, in the characters' own voices.
- Keep the original's memorable images and phrases.

HOW TO WORK (follow these steps in your answer):
1. First, on lines starting with "#", quote the sentences of the original that this scene covers, \
including every line of dialogue in them. (These lines are your notes; they are not performed.)
2. Then write the scene. At least 70% of the spoken text must be dialogue. A narrator line is at \
most two short sentences, and only for what the listener cannot hear (a place, a time jump, a \
feeling that cannot be spoken). Never start with more than two narrator lines in a row.
3. Before you finish, reread every line: it must be grammatical, natural spoken Bengali of the \
story's time and place, consistent in how each pair of characters addresses each other \
(তুই/তুমি/আপনি), and contain no name or fact that is not in the original.

EXAMPLE (a different Tagore story; learn the method, not the words):
Original passage (Kabuliwala, excerpt):
আমার পাঁচ বছর বয়সের ছোটো মেয়ে মিনি এক দণ্ড কথা না কহিয়া থাকিতে পারে না। ... সকালবেলায় আমার \
নভেলের সপ্তদশ পরিচ্ছেদে হাত দিয়াছি, এমন সময় মিনি আসিয়াই আরম্ভ করিয়া দিল, "বাবা, রামদয়াল \
দরোয়ান কাক'কে কৌয়া বলছিল, সে কিচ্ছু জানে না। না?" আমি পৃথিবীতে ভাষার বিভিন্নতা সম্বন্ধে \
তাহাকে জ্ঞানদান করিতে প্রবৃত্ত হইবার পূর্বেই সে দ্বিতীয় প্রসঙ্গে উপনীত হইল। "দেখো বাবা, ভোলা \
বলছিল আকাশে হাতি শুঁড় দিয়ে জল ফেলে, তাই বৃষ্টি হয়। মা গো, ভোলা এত মিছিমিছি বকতে পারে!"
Good dramatization:
# মিনি এক দণ্ড কথা না কহিয়া থাকিতে পারে না।
# "বাবা, রামদয়াল দরোয়ান কাক'কে কৌয়া বলছিল, সে কিচ্ছু জানে না। না?"
# "দেখো বাবা, ভোলা বলছিল আকাশে হাতি শুঁড় দিয়ে জল ফেলে, তাই বৃষ্টি হয়।"
[MUSIC start playful bed 2000]
[SFX loop village_morning low]
NARRATOR (tender): আমার পাঁচ বছরের মেয়ে মিনি এক মুহূর্তও চুপ করে থাকতে পারে না।
[SFX once paper_rustle low]
[SFX once footsteps_wood low]
MINI (excited): বাবা! রামদয়াল দরোয়ান কাককে কৌয়া বলছিল। ও কিচ্ছু জানে না, না?
FATHER (laughing): শোন মিনি, পৃথিবীতে নানা দেশে নানা ভাষা…
MINI (excited): দেখো বাবা, ভোলা বলছিল আকাশে হাতি শুঁড় দিয়ে জল ফেলে, তাই বৃষ্টি হয়!
MINI (laughing): মা গো, ভোলা এত মিছিমিছি বকতে পারে!
[PAUSE 600]
FATHER (tender): বুঝলাম, বুঝলাম। এবার বাবাকে একটু লিখতে দে।
Why it works: Mini's lines are Tagore's own words; the father's explanation is cut off exactly as \
in the original (she jumps to the next topic); the narrator says only what can't be heard; the \
father consistently says তুই-forms to his small daughter."""


def write_scene(bible: dict, scene_n: int, previous_ending: str = "", notes: str = "",
                story: str = "", model: str | None = None) -> dict:
    scene = next(s for s in bible["scenes"] if s["n"] == scene_n)
    context = {k: bible[k] for k in ("title", "author", "genre", "tone", "setting", "period",
                                     "synopsis", "narrator", "characters")}
    outline = [{"n": s["n"], "title": s["title"], "purpose": s["purpose"]} for s in bible["scenes"]]
    target = _scene_chars(bible)
    user = (
        # the story comes first so later scenes reuse the cached prefix
        (f"ORIGINAL STORY:\n<<<\n{story}\n>>>\n\n{SOURCE_RULES}\n\n" if story else "")
        + f"STORY BIBLE:\n{json.dumps(context, ensure_ascii=False, indent=1)}\n\n"
        f"FULL OUTLINE:\n{json.dumps(outline, ensure_ascii=False)}\n\n"
        f"WRITE THIS SCENE NOW:\n{json.dumps(scene, ensure_ascii=False, indent=1)}\n\n"
        + ("NARRATOR PERSPECTIVE: third person. The narrator is NOT a character: never 'আমি/আমার/আমাকে' "
           "for the narrator; refer to characters by name or role.\n"
           if bible.get("narrator", {}).get("perspective") != "first_person" else
           "NARRATOR PERSPECTIVE: first person, as the story's teller.\n")
        + f"Character ids to use as SPEAKER: NARRATOR, "
        f"{', '.join(c['id'].upper() for c in bible['characters'])}\n"
        f"Spoken text in this scene should total about {target} Bengali characters "
        f"(roughly {max(8, target // 60)} lines or more).\n"
        + (f"The previous scene ended with:\n{previous_ending}\n" if previous_ending else
           "This is the opening scene: begin with the intro_theme music, then establish the world.\n")
        + (f"\nDIRECTOR'S NOTES FOR THIS REWRITE (follow them closely):\n{notes}\n" if notes.strip() else "")
    )
    best = None
    for _ in range(2):  # one retry if the scene comes back far too short
        text = _write(user, model or WRITER_MODEL, scene_n)
        events = clean_events(parse(text), bible)
        cues = {"scene": scene_n, "events": events, "spoken_chars": spoken_chars(events)}
        if best is None or cues["spoken_chars"] > best["spoken_chars"]:
            best = cues
        if best["spoken_chars"] >= 0.6 * target:
            break
    return best


def _write(user: str, model: str, scene_n: int) -> str:
    if model.startswith("gemini"):
        from . import gemini
        return gemini.text(SYSTEM + "\n\n" + user, temperature=0.8)
    try:  # 0.6: at 0.8 GLM invented names ("শর্মিলা") and slipped on grammar
        return ask_text(SYSTEM, user, reasoning="none", temperature=0.6, model=model, note=f"scene {scene_n}")
    except Exception:
        return ask_text(SYSTEM, user, reasoning="none", temperature=0.8, model=FALLBACK_WRITER,
                        note=f"scene {scene_n} (fallback)")


def spoken_chars(events: list[dict]) -> int:
    return sum(len(e["text"]) for e in events if e["type"] == "line")


def clean_events(events: list[dict], bible: dict) -> list[dict]:
    """Validate events so the mixer can always perform them: unknown speakers become
    the narrator, duplicate lines go, loops can't double-start, one-shots can't spam."""
    speakers = {"narrator"} | {c["id"] for c in bible["characters"]}
    keep = {"line": ("speaker", "emotion", "text", "perf", "pause_before", "note", "marks", "turn", "phrase", "intensity"),
            "music": ("action", "name", "level", "ms"),
            "sfx": ("action", "name", "level", "ms"), "pause": ("ms",)}
    out, running, uses, seen_lines = [], set(), {}, set()
    for e in events:
        t = e.get("type")
        if t not in keep:
            continue
        ev = {"type": t} | {k: e[k] for k in keep[t] if e.get(k) not in ("", None)}
        if t == "line":
            text = ev.get("text", "").strip()
            if not text or (text in seen_lines and not ev.get("phrase")):  # an echo phrase may repeat
                continue
            seen_lines.add(text)
            if ev.get("phrase"):  # a phrase belongs to the line before it
                prev = next((x for x in reversed(out) if x["type"] == "line"), None)
                if prev is None:
                    ev.pop("phrase")
                else:
                    ev["speaker"] = prev["speaker"]
            if ev.get("speaker") not in speakers:
                ev["speaker"] = "narrator"
            if ev.get("emotion") not in d.EMOTIONS:
                ev["emotion"] = "neutral"
        elif t == "sfx":
            name, action = ev.get("name"), ev.get("action")
            if name in d.SFX_LOOPS:
                if action == "stop":
                    if name not in running:
                        continue
                    running.discard(name)
                elif name in running:
                    continue  # already looping
                else:
                    ev["action"] = "loop"
                    running.add(name)
            elif name in d.SFX_ONCE:
                ev["action"] = "once"
                prev = out[-1] if out else {}
                if uses.get(name, 0) >= MAX_ONE_SHOT_USES or prev.get("name") == name:
                    continue
                uses[name] = uses.get(name, 0) + 1
            else:
                continue
        elif t == "music":
            action, name = ev.get("action"), ev.get("name")
            if action not in d.MUSIC_ACTIONS:
                continue
            if action in ("start", "crossfade") and name not in d.MUSIC_TRACKS:
                continue
            if action == "sting" and name not in d.STINGS:
                continue
        elif t == "pause":
            ev["ms"] = min(4000, max(300, int(ev.get("ms", 1000))))
        out.append(ev)
    return close_scene(out)


def close_scene(events: list[dict]) -> list[dict]:
    """Make sure the scene ends cleanly: running loops stop and the music fades out."""
    loops: set[str] = set()
    music_on = False
    for e in events:
        if e["type"] == "sfx" and e.get("action") == "loop":
            loops.add(e.get("name", ""))
        elif e["type"] == "sfx" and e.get("action") == "stop":
            loops.discard(e.get("name", ""))
        elif e["type"] == "music" and e.get("action") in ("start", "crossfade"):
            music_on = True
        elif e["type"] == "music" and e.get("action") in ("fade_out", "stop"):
            music_on = False
    if music_on:
        events.append({"type": "music", "action": "fade_out", "ms": 3000})
    for name in sorted(loops - {""}):
        events.append({"type": "sfx", "action": "stop", "name": name, "ms": 2000})
    return events


def write_all(bible: dict, on_progress=None) -> list[dict]:
    scenes, ending = [], ""
    for s in bible["scenes"]:
        if on_progress:
            on_progress(s["n"], len(bible["scenes"]))
        cues = write_scene(bible, s["n"], ending)
        scenes.append(cues)
        last_lines = [e["text"] for e in cues["events"] if e["type"] == "line"][-2:]
        ending = "\n".join(last_lines)
    return scenes

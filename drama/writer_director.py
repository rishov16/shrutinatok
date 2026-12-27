"""The writer-director: Gemini writes each scene from the original story and directs every phrase of it
in one pass (the user's choice, 2026-12-27). Gemini thinks before it answers and has room for a fully
directed scene, so it is one call. If Gemini is unavailable, Sarvam 105B stands in with the two-call
method below.

Two calls, one agent. First it thinks (reasoning on) and writes a short scene plan: the passage it
covers with its key lines, the beats, the arc, what each character wants and hides, the peak and the
sound. Then, from that plan and the original, it writes the screenplay with thinking off, so the whole
4,096-token output cap goes to the script: every line carries its performance (emotion, intensity, pace,
volume, expressiveness, the pause before it and an acting note), split into phrases wherever the
delivery changes, with the scene's sound cues. On 2026-12-27 a single call with reasoning on spent the
whole cap thinking and returned no script, three times in a row.
"""
import json

from . import directions as d
from . import performance as perf
from .llm import chat
from .script import SOURCE_RULES, _scene_chars, clean_events, parse, spoken_chars

MODEL = "sarvam-105b"      # the standby
PRIMARY = "gemini"
THINKING = "light"         # reasoning on (reasoning_effort "low"): room left in the cap for the scene itself
TEMPERATURE = 0.6
CONTINUATIONS = 2          # extra calls if the script is cut off by the output cap
MIN_SHARE = 0.3            # a script with less than this share of the target length is a failure

PLAN_SYSTEM = """You are the head writer and director of a celebrated Bengali radio-drama company, preparing \
one scene before you write it. Think it through, then write a short plan (at most 350 words), in English with \
the Bengali quotes in Bengali:
1. PASSAGE: the part of the original this scene covers; quote its key lines of dialogue exactly.
2. BEATS: the scene's moments, in order.
3. ARC: the emotional arc, the turning point and the peak.
4. CHARACTERS: what each character wants in this scene and what they do not say.
5. DELIVERY: where the voices should be quiet, where they rise, where the long silence goes.
6. SOUND: the music and its changes, the ambience, and the sounds the action makes.
Write only the plan."""


def _example(ex: dict) -> str:
    """One of the acting pass's checked examples, written in the screenplay format."""
    marks = perf._parse(ex["marks"])
    out = []
    for n, (spk, _, text) in enumerate(ex["lines"], 1):
        rows = sorted([m for m in marks["lines"] if m["n"] == n], key=lambda m: m["part"])
        for k, r in enumerate(rows):
            bits = [r["emotion"], f"i{r['intensity']}", r["pace"], r["volume"], r["expressiveness"], f"pause {r['pause_before_ms']}"]
            if r["turn"]:
                bits.append("turn")
            if r["note"]:
                bits.append(f'"{r["note"]}"')
            words = r["text"] or text
            out.append((f"{spk} (" if k == 0 else "+ (") + " · ".join(bits) + f"): {words}")
    return f"EXAMPLE · {ex['title']}\n" + "\n".join(out)


SYSTEM = f"""You are the head writer and the director of a celebrated Bengali radio-drama company. In one \
pass you dramatize a scene from the original story and direct every phrase of it for the recording. \
Your actors are synthetic voices: they speak exactly the words you write and can only vary what you \
mark, so your words and your marks together are the whole performance.

WRITING
- Dramatize, do not read the book aloud. Characters speak natural spoken Bengali (চলিত ভাষা), true to \
their age, class, period and personality. Convert সাধু ভাষা to চলিত.
- Narration is short and vivid, only where the listener needs it: the place, a time jump, a feeling \
that cannot be spoken. Most of the scene is dialogue.
- Characters only say what a person would say out loud; actions are shown by sound or a short narrator line.
- Period-true words only; family-friendly; Bengali script; numbers as Bengali words. Never repeat a line \
(an echo phrase, below, is not a repeat).
- Write for the voice: short sentences at emotional peaks, real questions, "…" where a speaker \
hesitates, the small fillers and address words people of that place use (হুম…, আচ্ছা, ওমা, গো, রে), \
sparingly. Characters use each other's names so listeners know who is speaking.

DIRECTING THE ACTING (mark every phrase)
1. Find the scene's arc and turning points before you write.
2. Know what each character wants in each moment and what they are not saying; the acting note says it.
3. Phrase like an actor breathes, almost word by word where it matters: split a line into phrases at \
its breath groups and wherever the feeling, energy, intention or the person spoken to changes. A new \
phrase of the same line starts with "+". Up to {perf.MAX_PHRASES} phrases a line; a phrase can be one \
word only when that word stands alone (a name called, a cry, "হঠাৎ,"). The pause of a later phrase is \
the beat inside the line: 0-80 ms when the words run on, 150-600 ms for a real beat.
4. Echo: a storyteller or an actor may say a short phrase (up to {perf.ECHO_WORDS} words) again right \
after it, quieter and slower, so it sinks in. At most {perf.MAX_ECHOES} a line, in only a few lines.
5. Contrast: never three phrases in a row with the same pace, volume and expressiveness. Quick exchanges \
pick up their cues (100-300 ms); a painful answer waits (800-1500 ms); the biggest moment gets the \
longest silence before it.
6. Build and release: intensity (1-5) rises to the scene's peak and falls after it. Save 5 and \
"heightened" for the peak. A child or an excited character still has quiet moments.
7. Continuity: each character's delivery changes gradually; mark "turn" only at a real turn.
8. The narrator is a storyteller: restrained, warm, unhurried, never more intense than the characters.
9. Physical states are heard: fever slows and softens, running is rushed and breathless, a call across \
a courtyard is raised, a secret is hushed.

THE SCALES
- emotion: {", ".join(d.EMOTIONS)}
- intensity: i1 to i5
- pace: {", ".join(perf.PACE)}
- volume: {", ".join(perf.VOLUME)}
- expressiveness: {", ".join(perf.EXPRESSION)} (higher is livelier but less steady)

SOUND
- Establish the scene in sound before the first line; the music is lowered under speech automatically.
- One-shot sounds only where the action makes a sound (about one per three or four lines); music changes \
at the turning point; a sting only on a real shock; at the end the music fades and loops stop.
- intro_theme only at the very start of the first scene.
Music tracks: {", ".join(d.MUSIC_TRACKS)}. Stings: {", ".join(d.STINGS)}.
Ambience loops: {", ".join(d.SFX_LOOPS)}. One-shot sounds: {", ".join(d.SFX_ONCE)}. Levels: bed, low, mid, full.

FORMAT (one item per line; nothing else: no headings, no markdown, no explanations)
SPEAKER (emotion · i3 · pace · volume · expressiveness · pause 600 · "acting note"): the first phrase
+ (emotion · i3 · pace · volume · expressiveness · pause 200 · "acting note"): the next phrase of the same line
[MUSIC start <track> <level> <fade_ms>]   [MUSIC crossfade <track> <level> <fade_ms>]   [MUSIC swell <level> <ms>]
[MUSIC sting <sting>]   [MUSIC fade_out <ms>]   [MUSIC stop]
[SFX loop <ambience> <level>]   [SFX once <sound> <level>]   [SFX stop <ambience> <fade_ms>]   [PAUSE <ms>]
SPEAKER is NARRATOR or a character id in capitals. Add "turn" to the marks at a real turn.
"+" only ever continues the SAME speaker's line. When someone else speaks, start a new line with their \
SPEAKER name, even for a one-word reply.

EXAMPLES OF DIRECTED LINES (learn the method and the density of marks, not the words)

""" + "\n\n".join(_example(ex) for ex in perf.EXAMPLES)

# The writer's source rules, with the quoting step done in the model's reasoning instead of its answer.
_Q0 = SOURCE_RULES.index('1. First, on lines starting with "#"')
_Q1 = SOURCE_RULES.index("they are not performed.)") + len("they are not performed.)")
RULES = (SOURCE_RULES[:_Q0] + "1. First, in your reasoning, find the sentences of the original that this scene covers and "
         "every line of dialogue in them. Do not write them in your answer." + SOURCE_RULES[_Q1:]
         + "\n(The example above shows the passage on # lines and leaves out the marks. Your answer has no # "
           "lines, and every phrase in it is marked.)")


def write(bible: dict, scene_n: int, story: str, previous_ending: str = "", previous_mood: str = "") -> dict:
    """Write and direct one scene. Returns {"scene", "events", "spoken_chars", "by"}."""
    scene = next(s for s in bible["scenes"] if s["n"] == scene_n)
    context = {k: bible[k] for k in ("title", "author", "genre", "tone", "setting", "period",
                                     "synopsis", "narrator", "characters")}
    outline = [{"n": s["n"], "title": s["title"], "purpose": s["purpose"]} for s in bible["scenes"]]
    target = _scene_chars(bible)
    user = (
        f"ORIGINAL STORY:\n<<<\n{story}\n>>>\n\n{RULES}\n\n"
        f"STORY BIBLE:\n{json.dumps(context, ensure_ascii=False, indent=1)}\n\n"
        f"FULL OUTLINE:\n{json.dumps(outline, ensure_ascii=False)}\n\n"
        f"WRITE AND DIRECT THIS SCENE NOW:\n{json.dumps(scene, ensure_ascii=False, indent=1)}\n\n"
        + ("NARRATOR: third person, outside the story; never 'আমি/আমার/আমাকে' for the narrator.\n"
           if bible.get("narrator", {}).get("perspective") != "first_person" else "NARRATOR: first person, as the story's teller.\n")
        + f"SPEAKER ids: NARRATOR, {', '.join(c['id'].upper() for c in bible['characters'])}\n"
        f"Spoken text should total about {target} Bengali characters.\n"
        + (f"The previous scene ended with:\n{previous_ending}\n" if previous_ending else
           "This is the opening scene: begin with the intro_theme music, then establish the world.\n")
        + (f"The previous scene's mood at the end: {previous_mood}\n" if previous_mood else "")
    )
    if PRIMARY == "gemini":
        from . import gemini
        if gemini.available():
            try:
                text = gemini.text(SYSTEM + "\n\n" + user + "\n\nWrite and direct the scene now.", temperature=TEMPERATURE)
                events = perf.smooth(clean_events(parse(text), bible))
                chars = spoken_chars(events)
                if chars >= MIN_SHARE * target:
                    return {"scene": scene_n, "events": events, "spoken_chars": chars,
                            "by": f"Gemini ({gemini.model()})", "cut_off": False}
                print(f"Gemini returned a short script for scene {scene_n} ({chars} characters); Sarvam 105B stands in")
            except Exception as e:
                print(f"Gemini could not write scene {scene_n} ({e}); Sarvam 105B stands in")
    # Standby, Sarvam 105B: 1. think (reasoning on) and plan; if the thinking uses up the cap, plan again without it
    plan, finish = chat(MODEL, PLAN_SYSTEM, user, thinking=THINKING, temperature=0.4,
                        note=f"writer-director scene {scene_n}: plan", timeout=300)
    thought = True
    if finish == "length" or len(plan.strip()) < 200:
        plan, finish = chat(MODEL, PLAN_SYSTEM, user, thinking="off", temperature=0.4,
                            note=f"writer-director scene {scene_n}: plan (no reasoning)", timeout=300)
        thought = False
    # 2. write the directed script from the plan, thinking off, so the whole cap goes to the script
    ask = user + f"\n\nYOUR PLAN FOR THIS SCENE:\n{plan.strip()}\n\nNow write and direct the scene, following your plan."
    text, finish = chat(MODEL, SYSTEM, ask, thinking="off", temperature=TEMPERATURE,
                        note=f"writer-director scene {scene_n}: script", timeout=300)
    parts = [text]
    for k in range(CONTINUATIONS):
        if finish != "length":
            break
        written = "\n".join(t for t in "\n".join(parts).splitlines()[:-1])   # drop the cut-off last line
        parts = [written]
        more, finish = chat(MODEL, SYSTEM, ask + "\n\nYOUR SCRIPT SO FAR (it was cut off; do not repeat it):\n"
                            + "\n".join(written.splitlines()[-14:]) + "\n\nContinue the scene from exactly where it stops, "
                            "in the same format, and finish it.", thinking="off", temperature=TEMPERATURE,
                            note=f"writer-director scene {scene_n}: script (continued {k + 1})", timeout=300)
        parts.append(more)
    events = perf.smooth(clean_events(parse("\n".join(parts)), bible))
    chars = spoken_chars(events)
    if chars < MIN_SHARE * target:
        raise RuntimeError(f"The writer-director returned no usable script for scene {scene_n} "
                           f"({chars} spoken characters of about {target}).")
    return {"scene": scene_n, "events": events, "spoken_chars": chars, "plan": plan.strip(),
            "by": f"{MODEL} ({'reasoning on for the plan' if thought else 'plan without reasoning'})",
            "cut_off": finish == "length"}

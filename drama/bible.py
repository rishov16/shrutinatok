"""Step 2: read the whole story and produce a story bible + scene outline."""
from . import directions as d
import json

from .llm import _extract_json, ask_json, chat

SCENES_FOR_MINUTES = {5: 3, 10: 5, 15: 7}

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["title", "author", "genre", "tone", "setting", "period", "synopsis",
                 "narrator", "characters", "scenes"],
    "properties": {
        "title": {"type": "string"},
        "author": {"type": "string"},
        "genre": {"type": "string", "enum": d.GENRES},
        "tone": {"type": "string"},
        "setting": {"type": "string"},
        "period": {"type": "string"},
        "synopsis": {"type": "string"},
        "narrator": {
            "type": "object", "additionalProperties": False,
            "required": ["perspective", "style"],
            "properties": {
                "perspective": {"type": "string", "enum": ["first_person", "third_person"]},
                "style": {"type": "string"},
            },
        },
        "characters": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["id", "name", "gender", "age_group", "importance",
                             "personality", "speech_style", "voice"],
                "properties": {
                    "id": {"type": "string", "pattern": "^[a-z][a-z0-9_]*$"},
                    "name": {"type": "string"},
                    "gender": {"type": "string", "enum": d.GENDERS},
                    "age_group": {"type": "string", "enum": d.AGE_GROUPS},
                    "importance": {"type": "string", "enum": ["lead", "supporting", "minor"]},
                    "personality": {"type": "string"},
                    "speech_style": {"type": "string"},
                    "voice": {"type": "string"},
                },
            },
        },
        "scenes": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["n", "title", "location", "time_of_day", "music", "ambience",
                             "purpose", "beats", "characters"],
                "properties": {
                    "n": {"type": "integer"},
                    "title": {"type": "string"},
                    "location": {"type": "string"},
                    "time_of_day": {"type": "string"},
                    "music": {"type": "string", "enum": d.MUSIC_TRACKS},
                    "ambience": {"type": "string", "enum": d.SFX_LOOPS + ["none"]},
                    "purpose": {"type": "string"},
                    "beats": {"type": "array", "items": {"type": "string"}},
                    "characters": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
    },
}

SYSTEM = """You are the head writer of a celebrated Bengali radio-drama show, in the tradition of \
classic Bengali audio storytelling. You adapt literature into gripping audio dramas for listeners \
who only hear, never see.

Read the whole story, understand it deeply, and prepare the STORY BIBLE and SCENE OUTLINE for an \
audio drama adaptation.

Rules:
- Stay faithful to the plot, the characters, the key turning points and the ending.
- You may merge, reorder or invent small connecting moments so the drama works for the ear: \
conflict should be heard through dialogue, not only described.
- Keep a narrator only where the story needs one (the original's voice, transitions, inner thoughts). \
If the story is told in first person, the narrator is that character looking back.
- Character ids are short lowercase ASCII (e.g. "babu", "meher_ali"); names are in Bengali script.
- "voice" describes how the character should sound (pitch, texture, pace, accent) for casting.
- Every character who speaks in any scene must be in the character list, exactly once per person \
(never split one person into versions like "young X" / "day X"). Do not list the narrator. \
Sounds, songs and crowds are not characters: they are sound effects or music. A ghost or unseen \
voice is a character only if it speaks words.
- Each scene has one music track and one ambient sound from the allowed lists, chosen to match its mood \
and location; "beats" are 3-6 short points the scene must dramatize, in order.
- Write all descriptive fields (tone, setting, synopsis, personality, speech_style, voice, purpose, beats) \
in English so the production team can read them; names and titles in Bengali."""


# The planner: Gemini (the user's choice, 2026-12-27), answering in JSON that follows the schema.
# If Gemini is unavailable, Sarvam 105B (strict JSON schema) plans, then GLM 5.3.
BIBLE_MODEL = "gemini"
FALLBACK_PLANNER = "glm5.3"
REQUIRED = ("title", "genre", "characters", "scenes")


def make_bible(story: str, minutes: int = 10, model: str = BIBLE_MODEL, known: list | None = None,
               previously: str = "") -> dict:
    """known: characters established in earlier chapters (reused with the same ids);
    previously: what happened in earlier chapters, for continuity."""
    n_scenes = SCENES_FOR_MINUTES.get(minutes) or max(2, min(8, round(minutes / 2)))
    series = ""
    if known:
        series += ("This is one chapter of a longer story. These characters are already established; reuse "
                   "exactly these ids, names, genders, ages and voices, and add new characters only if they "
                   f"appear for the first time in this chapter:\n{json.dumps(known, ensure_ascii=False)}\n\n")
    if previously:
        series += f"What happened in earlier chapters:\n{previously}\n\n"
    task = series + f"Target length: about {minutes} minutes, in exactly {n_scenes} scenes.\n\nSTORY:\n<<<\n{story}\n>>>"
    bible = None
    if model == "gemini":
        from . import gemini
        if gemini.available():
            try:
                cand = gemini.ask(f"{SYSTEM}\n\n{task}\n\nReturn ONLY one JSON object that follows this JSON Schema:\n"
                                  f"{json.dumps(SCHEMA, ensure_ascii=False)}", temperature=0.4)
                if all(cand.get(k) for k in REQUIRED):
                    bible = cand
            except Exception as e:
                print(f"planner (Gemini) failed: {e}; Sarvam 105B plans instead")
    if bible is None:
        try:  # Sarvam 105B, reasoning on; ask_json retries once without reasoning if the answer is cut off
            cand = ask_json(SYSTEM, task, SCHEMA, "story_bible", reasoning="low", temperature=0.4)
            if all(cand.get(k) for k in REQUIRED):
                bible = cand
        except Exception as e:
            print(f"planner (Sarvam 105B) failed: {e}; GLM 5.3 plans instead")
    if bible is None:
        user = (series + f"Target length: about {minutes} minutes, in exactly {n_scenes} scenes.\n\n"
                f"Return ONLY one JSON object (no markdown) that follows this JSON Schema:\n"
                f"{json.dumps(SCHEMA, ensure_ascii=False)}\n\nSTORY:\n<<<\n{story}\n>>>")
        for _ in range(2):
            try:
                text, _ = chat(FALLBACK_PLANNER, SYSTEM, user, thinking="light", temperature=0.4,
                               note="story bible (fallback)", timeout=240)
                cand = _extract_json(text)
                if all(cand.get(k) for k in REQUIRED):
                    bible = cand
                    break
            except Exception:
                continue
    if bible is None:
        raise RuntimeError("The story could not be planned; try a shorter story or episode.")
    for i, sc in enumerate(bible["scenes"], start=1):
        sc["n"] = i
    if bible.get("genre") not in d.GENRES:
        bible["genre"] = "social_drama"
    bible["minutes"] = minutes
    return bible

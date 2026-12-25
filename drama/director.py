"""The director: an LLM that makes the creative calls the code used to make by rule.

  cast()            reads the characters and the voice catalogue, casts every role with a reason
  review_scene()    reads a written scene and approves it or sends notes back to the writer
  write_directed()  writer + director loop over all scenes (one rewrite per scene at most)

The voice catalogue (assets/voice_catalog.json, built by tools/profile_voices.py) holds
Sarvam's notes plus measured pitch, expressiveness, pace and Saaras-checked Bengali clarity.
If a voice has a "listened" description (from an audio-capable model), the director uses it.
"""
import json
from pathlib import Path

from . import voice as V
from .client import ROOT
from .llm import _extract_json, chat
from .script import FALLBACK_WRITER, spoken_chars, to_text, write_scene

DIRECTOR_MODEL = "glm5.3"
CATALOG = ROOT / "assets" / "voice_catalog.json"

CAST_SYSTEM = """You are the director of a celebrated Bengali radio-drama company, casting a new \
production. Listeners only hear, so casting is everything: each voice must fit the character, and \
characters who share scenes must be easy to tell apart.

You get the story bible (characters with personality, age, gender and the voice the writer imagined) \
and the company's voice catalogue. For each voice the catalogue gives: model, measured median pitch \
in Hz, gender judged from that pitch, the gender its name suggests (names can be wrong: trust the \
measured pitch), expressiveness (pitch spread in semitones; higher = more animated), speaking pace, \
Bengali clarity (checked by speech recognition), Sarvam's own notes, and, when available, a \
description from someone who listened to it ("listened"). Typical adult male voices sit around \
85-160 Hz, adult female around 165-255 Hz.

Rules:
- Cast the narrator and every character in the bible. Every role gets a different voice, except: \
if the narrator perspective is first_person, the narrator uses the same voice as the character telling \
the story.
- Prefer Sarvam's native Bengali personas and its recommended Bengali voices for the biggest roles.
- Children: a light, high, animated voice, pitch +0.05 to +0.15, pace 1.0-1.1. Elderly: slower pace \
(0.85-0.95), pitch -0.05 to -0.1. Villains or menace: deep, dramatic voices.
- The narrator needs a clear, warm, steady voice that suits the genre.
- Characters who appear together should differ clearly in pitch (more than ~25 Hz) or in gender.
- pace is 0.8-1.2, pitch is -0.2 to 0.2 (small adjustments on top of the voice).
- Give a short reason for each choice that names what in the voice fits the character.

Return ONLY JSON: {"cast": [{"role": "narrator" or a character id, "voice": "<speaker id>", \
"pace": 1.0, "pitch": 0.0, "reason": "..."}], "note": "one or two sentences on your casting idea"}"""

REVIEW_SYSTEM = """You are the director of a Bengali radio drama, reviewing a scene your writer just \
delivered, before it goes to the actors. Judge it as a demanding but practical director:
1. Is it faithful to the scene's beats in the outline and to the story's characters?
2. Is the Bengali natural spoken chalit Bengali that these characters would really say? Flag \
stilted, translated-sounding or wrong words, garbled idioms, modern or English words in a period \
story, and register slips (তুই/তুমি/আপনি inconsistencies between the same two characters).
3. Does any character speak actions or descriptions that belong to the narrator?
4. Are emotions right for each line, and is the sound design (music, sounds, pauses) apt for the \
mood, neither empty nor cluttered?
Approve if it's good enough to record; minor issues are fine. Otherwise give at most five concrete, \
actionable notes the writer can apply in one rewrite.
Return ONLY JSON: {"verdict": "approve" or "revise", "notes": "..."}"""


def load_catalog() -> dict:
    return json.loads(CATALOG.read_text()) if CATALOG.exists() else {}


def _catalog_for_prompt(catalog: dict) -> list:
    keep = ("model", "gender", "gender_by_name", "pitch_hz", "expressiveness_semitones",
            "pace_chars_per_sec", "bengali_clarity", "sarvam_notes", "listened")
    return [{"voice": k, **{f: v[f] for f in keep if f in v}} for k, v in catalog.items()]


AUDITION = ROOT / "out" / "audition"


def cast_by_ear(bible: dict) -> dict:
    """Gemini hears every voice sample, reads the characters and casts. Returns its raw JSON."""
    from . import gemini
    catalog = load_catalog()
    clips = [(f"Voice id: {spk} (Bulbul {catalog[spk]['model'].split(':')[1]})", AUDITION / f"{spk}.wav")
             for spk in catalog if (AUDITION / f"{spk}.wav").exists()]
    chars = [{k: c.get(k) for k in ("id", "name", "gender", "age_group", "importance", "personality", "voice")}
             for c in bible["characters"]]
    prompt = (CAST_SYSTEM.replace("You get the story bible", "You have just LISTENED to every voice above. "
              "Trust your ears over any numbers. You also get the story bible")
              + f"\n\nSTORY: {bible.get('title')} ({bible.get('genre')}, {bible.get('tone')})\n"
              f"NARRATOR: {json.dumps(bible.get('narrator', {}), ensure_ascii=False)}\n"
              f"CHARACTERS:\n{json.dumps(chars, ensure_ascii=False, indent=1)}\n"
              f"SCENES (who appears together): {json.dumps([s.get('characters', []) for s in bible['scenes']], ensure_ascii=False)}\n"
              f"MEASURED DATA (secondary):\n{json.dumps(_catalog_for_prompt(catalog), ensure_ascii=False)}\n"
              "Avoid voices that sound robotic or non-native in Bengali for big roles. "
              "In each reason, say what you HEARD in the voice that fits the character.")
    return gemini.ask(prompt, clips, temperature=0.3)


def cast(bible: dict) -> tuple[dict, dict]:
    """Main roles and the narrator get the native Bengali personas (the user's ear: much better
    than any v3 voice; Gemini and Prism ratings didn't hear that). Remaining roles are cast by
    Sarvam Prism from Gemini's listening notes, excluding voices already used."""
    from . import prism_cast
    voices = V.cast(bible)
    who = {c["id"]: c for c in bible["characters"]}
    reasons = {r: ("Narrator: native Bengali persona, a voice no character uses" if r == "narrator"
                   else f"Native Bengali persona for a main {who[r]['gender']} role")
               for r, v in voices.items() if v["model"] == "bulbul:v4-flash"}
    rest = [r for r, v in voices.items() if v["model"] != "bulbul:v4-flash" and r != "narrator"]
    catalog = load_catalog()
    by = "native Bengali personas for main roles"
    if rest and catalog and all("listened" in v for v in catalog.values()):
        try:
            used = {v["speaker"] for r, v in voices.items() if r not in rest}
            extra, notes = prism_cast.cast(bible, catalog, only=rest, exclude=used, include_narrator=False)
            for r in rest:
                if r in extra:
                    voices[r] = {**extra[r], "pace": voices[r]["pace"]}
                    reasons[r] = notes["reasons"].get(r, "")
            by += "; Sarvam Prism for supporting roles"
        except Exception as e:
            print(f"Prism casting failed ({e}); keeping rule-based supporting voices")
    for r in rest:
        reasons.setdefault(r, "Supporting role: rule-based v3 voice")
    return voices, {"note": "Main roles use Sarvam's native Bengali voices; the narrator never shares "
                            "a character's voice.", "reasons": reasons, "by": by}


def _apply(bible: dict, catalog: dict, data: dict, by: str) -> tuple[dict, dict]:
    fallback = V.cast(bible)
    voices, reasons = {}, {}
    for item in data.get("cast", []):
        role, spk = item.get("role"), item.get("voice")
        if role not in fallback or spk not in catalog:
            continue
        voices[role] = {"model": catalog[spk]["model"], "speaker": spk,
                        "pace": round(min(1.2, max(0.8, float(item.get("pace", 1.0)))), 2),
                        "pitch": round(min(0.2, max(-0.2, float(item.get("pitch", 0.0)))), 2)}
        reasons[role] = item.get("reason", "")
    for role, v in fallback.items():  # anyone the director missed keeps the rule-based voice
        if role not in voices:
            voices[role] = v
            reasons[role] = "(not cast by the director; rule-based choice)"
    return voices, {"note": data.get("note", ""), "reasons": reasons, "by": by}


FIDELITY_PROMPT = """You are the director of a Bengali radio drama and a careful reader of Bengali \
literature. Below are the ORIGINAL STORY and one SCENE your writer adapted from it (with sound \
directions in brackets). Check the scene against the part of the original it covers:
1. Fidelity: list every event, detail, relationship or line that contradicts, invents or distorts \
the original, or that belongs to a different part of the story. Note important moments of this \
part that are missing.
2. Bengali: list lines that are unnatural, garbled, ungrammatical, anachronistic or inconsistent \
in register (তুই/তুমি) for the period and characters.
3. Character: does each person speak and behave as in the original?
Then decide: approve (faithful and natural enough to record) or revise. Give concrete notes the \
writer can apply in one rewrite, quoting the original where it helps.
Return ONLY JSON: {"fidelity": 1-10, "bengali": 1-10, "verdict": "approve" or "revise", \
"problems": ["..."], "notes": "..."}"""


def review_fidelity(story: str, events: list) -> dict:
    """Gemini compares the scene with the original story (no Sarvam credits)."""
    from . import gemini
    r = gemini.ask(f"{FIDELITY_PROMPT}\n\nORIGINAL STORY:\n<<<\n{story}\n>>>\n\nSCENE:\n{to_text(events)}",
                   temperature=0.2)
    r["verdict"] = "revise" if r.get("verdict") == "revise" else "approve"
    r["by"] = f"Gemini ({gemini.model()})"
    return r


def review_scene(bible: dict, scene_n: int, events: list, story: str = "") -> dict:
    from . import gemini
    if story and gemini.available():
        try:
            return review_fidelity(story, events)
        except Exception as e:
            print(f"Gemini review failed ({e}); GLM 5.3 reviews instead")
    scene = next(s for s in bible["scenes"] if s["n"] == scene_n)
    ctx = {k: bible.get(k) for k in ("title", "genre", "tone", "period", "characters")}
    user = (f"STORY BIBLE:\n{json.dumps(ctx, ensure_ascii=False)}\n\n"
            f"SCENE OUTLINE:\n{json.dumps(scene, ensure_ascii=False)}\n\n"
            f"THE WRITER'S SCENE:\n{to_text(events)}")
    try:
        text, _ = chat(DIRECTOR_MODEL, REVIEW_SYSTEM, user, thinking="light", temperature=0.2,
                       note=f"director: review scene {scene_n}", timeout=180)
        r = _extract_json(text)
        return {"verdict": "revise" if r.get("verdict") == "revise" else "approve", "notes": r.get("notes", "")}
    except Exception as e:
        return {"verdict": "approve", "notes": f"(review skipped: {type(e).__name__})"}


def write_directed(bible: dict, on_progress=None, story: str = "") -> tuple[list, list]:
    """Writer drafts each scene; the director reviews it; one rewrite with the director's notes
    if needed. Returns (scenes, director_log)."""
    from . import performance
    scenes, log, ending, mood = [], [], "", ""
    total = len(bible["scenes"])
    for s in bible["scenes"]:
        if on_progress:
            on_progress(s["n"], total, "writing")
        draft = write_scene(bible, s["n"], ending, story=story)
        if on_progress:
            on_progress(s["n"], total, "director reviewing")
        review = review_scene(bible, s["n"], draft["events"], story)
        entry = {"scene": s["n"], "first_verdict": review["verdict"], "notes": review.get("notes", ""),
                 "fidelity": review.get("fidelity"), "bengali": review.get("bengali"),
                 "problems": review.get("problems", []), "reviewer": review.get("by", DIRECTOR_MODEL)}
        review["notes"] = "\n".join(review.get("problems", [])) + "\n" + review.get("notes", "")
        notes = (review["notes"] or "").strip()
        # "approve" with concrete notes still gets a polish pass, so good direction isn't wasted
        if review["verdict"] == "revise" or (notes and not notes.startswith("(review skipped")):
            if on_progress:
                on_progress(s["n"], total, "rewriting with the director's notes")
            redo = write_scene(bible, s["n"], ending, notes=review["notes"], story=story)
            if redo["spoken_chars"] >= 0.5 * max(1, draft["spoken_chars"]):
                draft = redo
                entry["rewritten"] = True
        if on_progress:
            on_progress(s["n"], total, "director marking the acting")
        try:  # the acting pass reads the whole scene and continues from the last scene's mood
            marks = performance.direct(bible, draft, mood)
            performance.apply(draft, marks)
            mood = performance.end_mood(marks) or mood
            entry["arc"] = draft.get("arc", [])
        except Exception as e:
            entry["acting"] = f"skipped ({type(e).__name__})"
        scenes.append(draft)
        log.append(entry)
        ending = "\n".join(e["text"] for e in draft["events"] if e["type"] == "line")[-400:]
    return scenes, log

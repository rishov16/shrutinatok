"""Gemini listens. No Sarvam credits are used.

    .venv/bin/python tools/listen.py voices
        hears every audition sample and writes what it heard into assets/voice_catalog.json
        ("listened": gender, age, timbre, naturalness, robotic artifacts, Bengali nativeness, fits)
    .venv/bin/python tools/listen.py scene out/postmaster_directed
        hears a rendered drama.mp3 against its script.txt and gives line-by-line performance notes
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from audition import LINE, OUT as AUDITION  # noqa: E402
from drama import gemini  # noqa: E402
from drama.director import CATALOG  # noqa: E402

VOICE_PROMPT = f"""You are the casting director of a Bengali radio-drama company, auditioning synthetic \
voices. Each clip above is labelled with its voice id and reads the same Bengali line: "{LINE}"

Listen carefully to every clip. For each voice return:
- gender: male or female, as it actually sounds
- age: child, teen, young adult, adult, middle-aged or elderly, as it sounds
- timbre: 3-6 words (e.g. "warm, husky, low", "bright, thin, nasal")
- naturalness: 1-10 (10 = indistinguishable from a skilled human actor; 1 = obviously robotic)
- robotic: the specific artifacts you hear (metallic, flat pitch, choppy joins, odd stress) or "none"
- bengali: 1-10, how native and fluent the Bengali sounds (accent, vowels, stress)
- best_for: the kinds of roles it would suit in a Bengali drama
Return ONLY JSON: {{"voices": {{"<voice id>": {{"gender": "...", "age": "...", "timbre": "...", \
"naturalness": 0, "robotic": "...", "bengali": 0, "best_for": "..."}}}}}}"""

SCENE_PROMPT = """You are the director of a Bengali radio drama, listening to a rendered scene with its \
script below. The voices are synthetic (Sarvam Bulbul); music and sound effects are mixed in.
Listen to the whole recording and give performance notes a sound engineer can act on:
1. overall: does it sound like a human radio drama or robotic? Why?
2. for each line that sounds wrong (robotic, flat, wrong emotion, too fast/slow, mispronounced, \
bad stress), quote its first words and say what is wrong and how to fix it (pace, pitch, \
emotion, rewording, punctuation, a pause).
3. the mix: music and effects too loud or soft, badly timed, or missing?
4. casting: do the voices fit the characters?
Return ONLY JSON: {"overall": "...", "naturalness": 0, "lines": [{"line": "...", "problem": "...", \
"fix": "..."}], "mix": "...", "casting": "..."}

SCRIPT:
"""


def voices() -> None:
    catalog = json.loads(CATALOG.read_text())
    clips = [(f"Voice id: {spk}", AUDITION / f"{spk}.wav") for spk in catalog if (AUDITION / f"{spk}.wav").exists()]
    print(f"Gemini ({gemini.model()}) is listening to {len(clips)} voices…")
    heard = gemini.ask(VOICE_PROMPT, clips).get("voices", {})
    for spk, h in heard.items():
        if spk in catalog:
            catalog[spk]["listened"] = h
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, indent=1))
    rows = sorted(((h.get("naturalness", 0), h.get("bengali", 0), spk, h) for spk, h in heard.items()), reverse=True)
    for nat, bn, spk, h in rows:
        print(f"  {spk:26} natural {nat:>2}/10  bengali {bn:>2}/10  {h.get('gender', ''):6} {h.get('age', ''):12} "
              f"{h.get('timbre', '')}  | robotic: {h.get('robotic', '')}")


def scene(folder: str) -> None:
    d = Path(folder)
    print(f"Gemini ({gemini.model()}) is listening to {d / 'drama.mp3'}…")
    notes = gemini.ask(SCENE_PROMPT + (d / "script.txt").read_text(), [("The recording:", d / "drama.mp3")])
    (d / "listening_notes.json").write_text(json.dumps(notes, ensure_ascii=False, indent=1))
    print(json.dumps(notes, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "voices":
        voices()
    else:
        scene(sys.argv[2])

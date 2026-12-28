"""Steps 5-6: cast characters to Bulbul voices and render lines to cached WAV clips."""
import base64
import hashlib
import json
import re
from pathlib import Path

from . import credits
from .client import ROOT, get_client

CACHE = ROOT / "cache" / "tts"
LANG = "bn-IN"
SAMPLE_RATE = 24000
MAX_TTS_CHARS = 2400
TTS_COST = {"bulbul:v4-flash": 2.0 / 1000, "bulbul:v3": 3.0 / 1000}  # ₹ per character

# Bulbul v4 Flash personas made for Bengali.
BN_V4 = {
    "bimal_bn_suspense": "male",
    "arnab_bn_conversation": "male",
    "roopa_bn_conversational": "female",
}
# Bulbul v3 speakers (all support bn-IN). Genders are first guesses: confirm with tools/audition.py.
V3 = {
    "shubh": "male", "aditya": "male", "rahul": "male", "rohan": "male", "amit": "male",
    "dev": "male", "ratan": "male", "varun": "male", "manan": "male", "sumit": "male",
    "kabir": "male", "aayan": "male", "ashutosh": "male", "advait": "male", "anand": "male",
    "tarun": "male", "sunny": "male", "mani": "male", "gokul": "male", "vijay": "male",
    "mohit": "male", "rehan": "male", "soham": "male",
    "ishita": "female", "ritu": "female", "priya": "female", "neha": "female", "pooja": "female",
    "simran": "female", "kavya": "female", "shreya": "female", "roopa": "female",
    "tanya": "female", "shruti": "female", "suhani": "female", "kavitha": "female",
    "rupali": "female",
}

# emotion -> (pace, pitch, loudness, temperature)
# No pitch shifts: in a Gemini-judged A/B test (2026-12-25), shifting pitch for emotion made questions
# fall flat and sound robotic (6/10); plain pitch, slightly slower pace and higher temperature scored 9/10.
EMOTION = {
    "neutral":  (0.95, 0.0, 1.0, 0.7),
    "hushed":   (0.90, 0.0, 0.8, 0.7),
    "whisper":  (0.90, 0.0, 0.6, 0.65),
    "scared":   (1.05, 0.0, 0.95, 0.85),
    "angry":    (1.05, 0.0, 1.4, 0.85),
    "shout":    (1.00, 0.0, 1.8, 0.85),
    "tender":   (0.90, 0.0, 0.95, 0.75),
    "sad":      (0.88, 0.0, 0.9, 0.75),
    "laughing": (1.05, 0.0, 1.1, 0.9),
    "sly":      (0.95, 0.0, 0.95, 0.8),
    "distant":  (0.95, 0.0, 0.8, 0.7),
    "excited":  (1.08, 0.0, 1.15, 0.9),
    "weary":    (0.88, 0.0, 0.9, 0.7),
    "wistful":  (0.90, 0.0, 0.9, 0.75),
    "longing":  (0.90, 0.0, 0.9, 0.78),
    "anxious":  (1.04, 0.0, 0.95, 0.8),
    "pleading": (0.95, 0.0, 0.95, 0.82),
    "proud":    (1.0, 0.0, 1.1, 0.8),
    "shy":      (0.94, 0.0, 0.8, 0.7),
    "teasing":  (1.04, 0.0, 1.05, 0.85),
    "amused":   (1.0, 0.0, 1.0, 0.85),
    "joyful":   (1.06, 0.0, 1.1, 0.88),
    "relieved": (0.95, 0.0, 0.95, 0.75),
    "resigned": (0.88, 0.0, 0.85, 0.62),
    "bitter":   (0.98, 0.0, 1.05, 0.78),
    "stern":    (0.95, 0.0, 1.15, 0.65),
    "coaxing":  (0.94, 0.0, 0.9, 0.78),
    "awed":     (0.9, 0.0, 0.85, 0.78),
    "feverish": (0.86, 0.0, 0.8, 0.72),
}
# The first settings, kept only so clips already voiced with them stay cached (voice "style": "v1").
EMOTION_V1 = {
    "neutral": (1.00, 0.00, 1.0, 0.6), "hushed": (0.92, -0.04, 0.8, 0.6), "whisper": (0.88, -0.05, 0.6, 0.5),
    "scared": (1.12, 0.08, 0.95, 0.8), "angry": (1.08, -0.03, 1.4, 0.8), "shout": (1.05, 0.05, 1.8, 0.85),
    "tender": (0.90, 0.00, 0.85, 0.6), "sad": (0.85, -0.07, 0.85, 0.6), "laughing": (1.10, 0.08, 1.1, 0.9),
    "sly": (0.95, -0.04, 0.9, 0.7), "distant": (1.00, 0.00, 0.75, 0.6), "excited": (1.15, 0.08, 1.2, 0.85),
    "weary": (0.85, -0.07, 0.85, 0.5),
}
AGE = {"child": (1.03, 0.0), "young": (1.0, 0.0), "adult": (1.0, 0.0),
       "middle_aged": (0.97, 0.0), "elderly": (0.92, 0.0)}  # (pace x, pitch +): age comes from the voice choice
SUSPENSE_GENRES = {"ghost", "thriller", "detective", "tragedy"}


def voice(model: str, speaker: str, pace: float = 1.0, pitch: float = 0.0) -> dict:
    return {"model": model, "speaker": speaker, "pace": pace, "pitch": pitch}


NATIVE = {"male_lead": "arnab_bn_conversation", "female_lead": "roopa_bn_conversational",
          "deep": "bimal_bn_suspense"}


def cast(bible: dict) -> dict:
    """Main roles get the three native Bengali personas: on 2026-12-25 the user heard them as far
    more expressive and more Bengali than any v3 voice. Male lead -> arnab, female lead -> roopa,
    narrator -> bimal (deep, an older storyteller). The narrator never shares a character's voice,
    even in first-person stories. Supporting roles take what's left, then v3 voices by gender."""
    order = {"lead": 0, "supporting": 1, "minor": 2}
    chars = sorted(bible["characters"], key=lambda c: order[c["importance"]])
    free = list(BN_V4)
    result = {}

    def take(cid, spk):
        free.remove(spk)
        result[cid] = voice("bulbul:v4-flash", spk)

    male = next((c for c in chars if c["gender"] == "male"), None)
    female = next((c for c in chars if c["gender"] == "female"), None)
    if male:
        take(male["id"], NATIVE["male_lead"])
    if female:
        take(female["id"], NATIVE["female_lead"])
    narrator = NATIVE["deep"] if NATIVE["deep"] in free else next((s for s in free if BN_V4[s] == "male"), None)
    if narrator:
        free.remove(narrator)
        result["narrator"] = voice("bulbul:v4-flash", narrator)
    free_v3 = {"male": [s for s, g in V3.items() if g == "male"],
               "female": [s for s, g in V3.items() if g == "female"]}
    for c in chars:
        if c["id"] in result:
            continue
        pick = next((s for s in free if BN_V4[s] == c["gender"]), None)
        if pick:
            take(c["id"], pick)
        else:
            pool = free_v3[c["gender"]]
            result[c["id"]] = voice("bulbul:v3", pool.pop(0) if pool else list(V3)[len(result) % len(V3)])
    if "narrator" not in result:  # every native voice went to a character
        result["narrator"] = voice("bulbul:v3", "anand")
    for c in chars:
        result[c["id"]]["pace"] = AGE.get(c["age_group"], (1.0, 0.0))[0]
    return result


def _split(text: str) -> list[str]:
    if len(text) <= MAX_TTS_CHARS:
        return [text]
    parts, cur = [], ""
    for sent in re.split(r"(?<=[।!?])\s+", text):
        if len(cur) + len(sent) + 1 > MAX_TTS_CHARS and cur:
            parts.append(cur)
            cur = ""
        cur = f"{cur} {sent}".strip()
    return parts + [cur] if cur else parts


def _params(v: dict, emotion: str, perf: dict | None = None) -> dict:
    table = EMOTION_V1 if v.get("style") == "v1" else EMOTION
    pace, pitch, loud, temp = table.get(emotion, table["neutral"])
    if perf:  # the director's acting marks for this line
        pace, loud, temp = perf["pace"], perf["loudness"], perf["temperature"]
    if v.get("expressiveness"):  # set at the auditions by the casting director
        temp = round(min(1.0, max(0.3, temp + v["expressiveness"])), 2)
    return {
        "model": v["model"], "speaker": v["speaker"], "language_code": v.get("lang", LANG),
        "pace": round(min(2.0, max(0.5, pace * v.get("pace", 1.0))), 2),
        "pitch": round(min(0.5, max(-0.5, pitch + v.get("pitch", 0.0))), 2),
        "loudness": loud, "temperature": temp, "speech_sample_rate": SAMPLE_RATE,
    }


def _clip_path(chunk: str, params: dict) -> Path:
    key = hashlib.sha256(json.dumps([chunk, params], ensure_ascii=False).encode()).hexdigest()[:24]
    return CACHE / f"{key}.wav"


def uncached_chars(text: str, v: dict, emotion: str = "neutral", perf: dict | None = None) -> int:
    """How many characters this line would bill (0 if already cached)."""
    params = _params(v, emotion, perf)
    return sum(len(c) for c in _split(text) if not _clip_path(c, params).exists())


TTS_TIMEOUT, TTS_TRIES = 90, 3   # a stuck connection once froze a run for over an hour


def _convert(chunk: str, params: dict):
    """One Bulbul call, with a time limit and retries."""
    import time
    last = None
    for attempt in range(TTS_TRIES):
        try:
            return get_client().text_to_speech.convert(text=chunk, **params,
                                                       request_options={"timeout_in_seconds": TTS_TIMEOUT, "max_retries": 1})
        except Exception as e:   # timeouts and network errors: wait a little and try again
            last = e
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Sarvam Bulbul did not answer after {TTS_TRIES} tries: {last}")


def render_line(text: str, v: dict, emotion: str = "neutral", perf: dict | None = None) -> list[Path]:
    """Render one line; returns WAV clip paths. Cached: same text+voice+delivery is free."""
    params = _params(v, emotion, perf)
    CACHE.mkdir(parents=True, exist_ok=True)
    paths = []
    for chunk in _split(text):
        out = _clip_path(chunk, params)
        if not out.exists():
            resp = _convert(chunk, params)
            out.write_bytes(base64.b64decode("".join(resp.audios)))
            credits.log_tts(params["model"], len(chunk), v["speaker"])
        paths.append(out)
    return paths


def series_cast(bible: dict, existing: dict | None = None) -> dict:
    """Cast for a chapter of a longer story: characters cast in earlier chapters keep their voices;
    only new characters get voices, from those not yet used."""
    existing = dict(existing or {})
    if not existing:
        return cast(bible)
    fresh = cast(bible)
    used = {v["speaker"] for v in existing.values()}
    pool = [(m, s, g) for m, s, g in [("bulbul:v4-flash", s, g) for s, g in BN_V4.items()] +
            [("bulbul:v3", s, g) for s, g in V3.items()] if s not in used]
    for c in bible["characters"]:
        if c["id"] in existing:
            continue
        v = fresh.get(c["id"])
        if v and v["speaker"] in used:  # the rule-based pick is taken: next free voice of that gender
            m, s, _ = next(((m, s, g) for m, s, g in pool if g == c.get("gender")), pool[0])
            v = voice(m, s, AGE.get(c.get("age_group"), (1.0, 0.0))[0])
        if v:
            existing[c["id"]] = v
            used.add(v["speaker"])
            pool = [p for p in pool if p[1] != v["speaker"]]
    existing.setdefault("narrator", fresh["narrator"])
    return existing

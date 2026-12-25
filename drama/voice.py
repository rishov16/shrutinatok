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
EMOTION = {
    "neutral":  (1.00,  0.00, 1.0, 0.6),
    "hushed":   (0.92, -0.04, 0.8, 0.6),
    "whisper":  (0.88, -0.05, 0.6, 0.5),
    "scared":   (1.12,  0.08, 0.95, 0.8),
    "angry":    (1.08, -0.03, 1.4, 0.8),
    "shout":    (1.05,  0.05, 1.8, 0.85),
    "tender":   (0.90,  0.00, 0.85, 0.6),
    "sad":      (0.85, -0.07, 0.85, 0.6),
    "laughing": (1.10,  0.08, 1.1, 0.9),
    "sly":      (0.95, -0.04, 0.9, 0.7),
    "distant":  (1.00,  0.00, 0.75, 0.6),
    "excited":  (1.15,  0.08, 1.2, 0.85),
    "weary":    (0.85, -0.07, 0.85, 0.5),
}
AGE = {"child": (1.05, 0.15), "young": (1.02, 0.04), "adult": (1.0, 0.0),
       "middle_aged": (0.97, -0.04), "elderly": (0.9, -0.1)}  # (pace x, pitch +)
SUSPENSE_GENRES = {"ghost", "thriller", "detective", "tragedy"}


def voice(model: str, speaker: str, pace: float = 1.0, pitch: float = 0.0) -> dict:
    return {"model": model, "speaker": speaker, "pace": pace, "pitch": pitch}


def cast(bible: dict) -> dict:
    """Return {speaker_id: voice}. Leads get the Bengali personas first, then Bulbul v3
    voices by gender; age shifts pace and pitch; reused voices get a pitch offset."""
    suspense = bible["genre"] in SUSPENSE_GENRES
    first_person = bible.get("narrator", {}).get("perspective") == "first_person"
    # quiet stories prefer the conversational persona; suspense stories the suspense one
    free_v4 = sorted(BN_V4, key=lambda s: ("suspense" in s) != suspense)
    result = {}
    if not first_person:
        narrator_v4 = "bimal_bn_suspense" if suspense else "arnab_bn_conversation"
        result["narrator"] = voice("bulbul:v4-flash", narrator_v4)
        free_v4.remove(narrator_v4)
    free_v3 = {"male": [s for s, g in V3.items() if g == "male"],
               "female": [s for s, g in V3.items() if g == "female"]}
    used: dict[str, int] = {}
    order = {"lead": 0, "supporting": 1, "minor": 2}
    for c in sorted(bible["characters"], key=lambda c: order[c["importance"]]):
        pace_x, pitch_add = AGE.get(c["age_group"], (1.0, 0.0))
        pick = next((s for s in free_v4 if BN_V4[s] == c["gender"]), None)
        if pick:
            free_v4.remove(pick)
            v = voice("bulbul:v4-flash", pick)
        else:
            pool = free_v3[c["gender"]]
            name = pool.pop(0) if pool else list(V3)[len(used) % len(V3)]
            v = voice("bulbul:v3", name)
        n = used.get(v["speaker"], 0)
        used[v["speaker"]] = n + 1
        v["pace"] = round(pace_x, 2)
        v["pitch"] = round(pitch_add + 0.06 * n, 2)
        result[c["id"]] = v
    if first_person:
        # the story is told by one of its characters: the narrator is that character's voice
        teller = next((c["id"] for c in sorted(bible["characters"], key=lambda c: order[c["importance"]])),
                      None)
        result["narrator"] = dict(result[teller]) if teller else voice("bulbul:v4-flash", "arnab_bn_conversation")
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


def _params(v: dict, emotion: str) -> dict:
    pace, pitch, loud, temp = EMOTION.get(emotion, EMOTION["neutral"])
    return {
        "model": v["model"], "speaker": v["speaker"], "language_code": LANG,
        "pace": round(min(2.0, max(0.5, pace * v.get("pace", 1.0))), 2),
        "pitch": round(min(0.5, max(-0.5, pitch + v.get("pitch", 0.0))), 2),
        "loudness": loud, "temperature": temp, "speech_sample_rate": SAMPLE_RATE,
    }


def _clip_path(chunk: str, params: dict) -> Path:
    key = hashlib.sha256(json.dumps([chunk, params], ensure_ascii=False).encode()).hexdigest()[:24]
    return CACHE / f"{key}.wav"


def uncached_chars(text: str, v: dict, emotion: str = "neutral") -> int:
    """How many characters this line would bill (0 if already cached)."""
    params = _params(v, emotion)
    return sum(len(c) for c in _split(text) if not _clip_path(c, params).exists())


def render_line(text: str, v: dict, emotion: str = "neutral") -> list[Path]:
    """Render one line; returns WAV clip paths. Cached: same text+voice+emotion is free."""
    params = _params(v, emotion)
    CACHE.mkdir(parents=True, exist_ok=True)
    paths = []
    for chunk in _split(text):
        out = _clip_path(chunk, params)
        if not out.exists():
            resp = get_client().text_to_speech.convert(text=chunk, **params)
            out.write_bytes(base64.b64decode("".join(resp.audios)))
            credits.log_tts(params["model"], len(chunk), v["speaker"])
        paths.append(out)
    return paths

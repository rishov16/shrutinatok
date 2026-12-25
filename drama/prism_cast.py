"""Casting decided by Sarvam Prism (Decisions API), from what Gemini heard.

Gemini listened to every voice and described it (assets/voice_catalog.json, "listened").
Prism gets one multiple-choice question per role, with every voice as an option described in
words, and returns a calibrated probability for each voice. Code then picks the best overall
combination: no two roles share a voice, and characters who appear together sound different.
Prism is billed on input tokens only (₹4 per 1M), so casting a story costs a fraction of a paisa.
"""
import itertools
import json
import math

from . import credits
from .client import get_client

PRISM = "sarvam-prism"
PRISM_PER_TOKEN = 4e-6
TOP_K = 5


def describe(spk: str, v: dict) -> str:
    h = v.get("listened", {})
    parts = [f"{h.get('gender', v.get('gender'))}, sounds {h.get('age', 'adult')}",
             h.get("timbre", ""),
             f"naturalness {h.get('naturalness', '?')}/10, Bengali {h.get('bengali', '?')}/10",
             f"suits: {h.get('best_for', '')}" if h.get("best_for") else "",
             f"flaws: {h.get('robotic')}" if h.get("robotic") and h.get("robotic") != "none" else "",
             v.get("sarvam_notes", "")]
    return "; ".join(p for p in parts if p)[:300]


def _pitch(catalog: dict, spk: str) -> float:
    return catalog[spk].get("pitch_hz", 150)


def _gender(catalog: dict, spk: str) -> str:
    return catalog[spk].get("listened", {}).get("gender") or catalog[spk].get("gender")


def cast(bible: dict, catalog: dict, only: list | None = None, exclude: set = frozenset(),
         include_narrator: bool = True) -> tuple[dict, dict]:
    first_person = bible.get("narrator", {}).get("perspective") == "first_person"
    roles = [c for c in bible["characters"] if only is None or c["id"] in only]
    catalog = {k: v for k, v in catalog.items() if k not in exclude}
    state = (f"A Bengali audio drama: {bible.get('title')} ({bible.get('genre')}; {bible.get('tone')}). "
             f"{bible.get('synopsis', '')}\nCharacters:\n" +
             "\n".join(f"- {c['id']}: {c['name']}, {c['gender']}, {c['age_group']}, {c['importance']}. "
                       f"{c.get('personality', '')} Should sound: {c.get('voice', '')}" for c in roles))
    options = {spk: describe(spk, v) for spk, v in catalog.items()}
    questions = {}
    for c in roles:
        questions[c["id"]] = {
            "type": "choice",
            "instructions": (f"Which voice should play {c['name']} ({c['id']})? Pick the voice whose sound "
                             f"best matches this character's gender, age and nature, and that sounds natural "
                             f"in Bengali. A child or teenager needs a voice that sounds young."),
            "criteria": options,
        }
    if include_narrator and not first_person:
        questions["narrator"] = {
            "type": "choice",
            "instructions": "Which voice should narrate this drama? Clear, warm, natural Bengali that suits the genre.",
            "criteria": options,
        }
    r = get_client().decisions.create(model=PRISM, state=state, questions=questions)
    tokens = getattr(r.usage, "input_tokens", 0) or 0
    credits.record("llm", tokens * PRISM_PER_TOKEN, "prism: casting", model=PRISM, prompt_tokens=tokens)

    probs = {role: dict(a.probabilities) for role, a in r.answers.items()}
    tops = {role: sorted(p.items(), key=lambda kv: -kv[1])[:TOP_K] for role, p in probs.items()}

    # best combination of distinct voices; characters who share scenes must differ in gender or by 25 Hz
    together = [set(s.get("characters", [])) for s in bible["scenes"]]
    order = list(tops)
    best, best_score = None, -math.inf
    for combo in itertools.product(*(tops[r] for r in order)):
        voices = [spk for spk, _ in combo]
        if len(set(voices)) < len(voices):
            continue
        pick = dict(zip(order, voices))
        ok = all(_gender(catalog, pick[a]) != _gender(catalog, pick[b])
                 or abs(_pitch(catalog, pick[a]) - _pitch(catalog, pick[b])) > 25
                 for scene in together for a, b in itertools.combinations(sorted(scene & set(pick)), 2))
        score = sum(math.log(max(p, 1e-6)) for _, p in combo) - (0 if ok else 50)
        if score > best_score:
            best, best_score = pick, score
    voices, reasons = {}, {}
    for role, spk in best.items():
        voices[role] = {"model": catalog[spk]["model"], "speaker": spk, "pace": 1.0, "pitch": 0.0}
        p = probs[role]
        runners = ", ".join(f"{s} {q:.2f}" for s, q in tops[role] if s != spk)[:80]
        reasons[role] = (f"Prism {p[spk]:.2f} (next: {runners}). "
                         f"Gemini heard: {catalog[spk].get('listened', {}).get('timbre', '')}.")
    note = "Gemini listened to every voice; Sarvam Prism scored all 40 for each role; " \
           "the best distinct combination was chosen."
    return voices, {"note": note, "reasons": reasons, "probabilities": probs, "by": "Sarvam Prism + Gemini's ears"}

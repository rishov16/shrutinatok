"""Hackathon credit ledger. Every paid Sarvam call is logged with its estimated cost
(rates from docs.sarvam.ai/api/getting-started/pricing, assuming 1 credit = ₹1).
The ledger is an estimate: correct it from the dashboard with
    .venv/bin/python tools/credits.py --set-balance <credits left>
"""
import json
from datetime import date, datetime

from .client import ROOT

LEDGER = ROOT / "credits_ledger.jsonl"
BUDGET = 1000.0
HACKATHON_DAYS = [date(2026, 12, d) for d in range(25, 30)]  # last full day Dec 29

TTS_PER_CHAR = {"bulbul:v4-flash": 2.0 / 1000, "bulbul:v3": 3.0 / 1000}
# (input, cached input, output) per token. Only sarvam-105b's rates are published in the
# docs we read; other Token Factory models are estimated at the same rates.
LLM_PER_TOKEN = {"sarvam-105b": (10e-6, 0.25e-6, 25e-6), "sarvam-105b-conversations": (10e-6, 0.25e-6, 25e-6)}
DOC_AI_PER_PAGE = 0.5
STT_PER_MINUTE = 0.49  # Saaras, pay as you go
TRANSLATE_PER_CHAR = 2.0 / 1000  # Sarvam Translate (Mayura / Sarvam-Translate), pay as you go


def record(kind: str, cost: float, note: str = "", **units) -> None:
    entry = {"at": datetime.now().isoformat(timespec="seconds"), "kind": kind,
             "cost": round(cost, 4), "note": note, **units}
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def log_tts(model: str, chars: int, note: str = "") -> None:
    record("tts", chars * TTS_PER_CHAR.get(model, 3.0 / 1000), note, model=model, chars=chars)


def log_llm(model: str, usage, note: str = "") -> None:
    if usage is None:
        return
    inp, cached, out = LLM_PER_TOKEN.get(model, LLM_PER_TOKEN["sarvam-105b"])
    p = getattr(usage, "prompt_tokens", 0) or 0
    c = getattr(getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0) or 0
    o = getattr(usage, "completion_tokens", 0) or 0
    cost = (p - c) * inp + c * cached + o * out
    record("llm", cost, note, model=model, prompt_tokens=p, cached_tokens=c, completion_tokens=o,
           estimated_rate=model not in LLM_PER_TOKEN)


def log_translate(chars: int, note: str = "") -> None:
    record("translate", round(chars * TRANSLATE_PER_CHAR, 4), note, chars=chars)


def log_stt(seconds: float, note: str = "") -> None:
    record("stt", seconds / 60 * STT_PER_MINUTE, note, seconds=round(seconds, 2))


def log_doc_ai(pages: int, note: str = "") -> None:
    record("doc_ai", pages * DOC_AI_PER_PAGE, note, pages=pages)


def entries() -> list[dict]:
    if not LEDGER.exists():
        return []
    return [json.loads(l) for l in LEDGER.read_text(encoding="utf-8").splitlines() if l.strip()]


def summary() -> dict:
    es = entries()
    spent = sum(e["cost"] for e in es)
    today = date.today()
    by_day, by_kind = {}, {}
    for e in es:
        day = e["at"][:10]
        by_day[day] = by_day.get(day, 0) + e["cost"]
        by_kind[e["kind"]] = by_kind.get(e["kind"], 0) + e["cost"]
    remaining = BUDGET - spent
    days_left = [d for d in HACKATHON_DAYS if d >= today] or [today]
    spent_today = by_day.get(today.isoformat(), 0)
    # today's allowance: what was left at the start of today, split over the days left
    allowance = (remaining + spent_today) / len(days_left)
    return {"budget": BUDGET, "spent": spent, "remaining": remaining, "spent_today": spent_today,
            "today_allowance": allowance, "days_left": len(days_left), "by_day": by_day, "by_kind": by_kind}


def line() -> str:
    s = summary()
    return (f"credits: ₹{s['spent']:.2f} spent, ₹{s['remaining']:.2f} left · "
            f"today ₹{s['spent_today']:.2f} of ₹{s['today_allowance']:.0f} allowance "
            f"({s['days_left']} days left)")

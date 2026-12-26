"""Auditions: every story gets its cast the way a radio-drama company would cast it.

1. lines()       GLM 5.3 writes one short audition line per role (narrator included), in character
2. shortlist()   candidates per role from the voice catalogue: Sarvam's native Bengali voices first
                 (with pitch variants for age), then the best-rated general voices of the right gender
3. record()      every candidate reads its role's line (cached; re-runs are free)
4. judge()       Gemini listens to every take and scores it for each role
5. assign()      the best overall cast: one voice per role, the narrator never shares a character's voice

hold() runs all five and returns (cast, report). estimate() gives the cost before anything is recorded.
"""
import itertools
import json
from pathlib import Path

from . import gemini
from .director import load_catalog
from .llm import _extract_json, chat
from .voice import BN_V4, TTS_COST, render_line, uncached_chars

AUDITION_PERF = {"pace": 0.95, "loudness": 1.0, "temperature": 0.75}
TAKES_PER_ROLE = 4

# Native Bengali voices and the variants worth hearing for each kind of role.
NATIVE = {
    ("male", "young"): [("arnab_bn_conversation", -0.12), ("arnab_bn_conversation", 0.0), ("bimal_bn_suspense", 0.05)],
    ("male", "adult"): [("arnab_bn_conversation", -0.12), ("bimal_bn_suspense", 0.0)],
    ("male", "middle_aged"): [("bimal_bn_suspense", 0.0), ("arnab_bn_conversation", -0.15)],
    ("male", "elderly"): [("bimal_bn_suspense", -0.05), ("arnab_bn_conversation", -0.18)],
    ("male", "child"): [("arnab_bn_conversation", 0.08), ("arnab_bn_conversation", 0.0)],
    ("female", "child"): [("roopa_bn_conversational", 0.15), ("roopa_bn_conversational", 0.08)],
    ("female", "young"): [("roopa_bn_conversational", 0.05), ("roopa_bn_conversational", 0.0)],
    ("female", "adult"): [("roopa_bn_conversational", 0.0)],
    ("female", "middle_aged"): [("roopa_bn_conversational", -0.05)],
    ("female", "elderly"): [("roopa_bn_conversational", -0.1)],
}
AGE_WORDS = {"child": ("child", "teen"), "young": ("young adult", "teen"), "adult": ("adult", "young adult"),
             "middle_aged": ("middle-aged", "adult"), "elderly": ("elderly", "middle-aged")}

LINES_PROMPT = """You are casting a Bengali radio drama. For every role below, write ONE audition line \
(at most 90 characters) that this character would really say in the story: natural spoken (chalit) \
Bengali, true to their age, personality and the story's period, showing their typical feeling. Use a \
line from the original story where the character speaks, if there is a good one. For the narrator, \
write one atmospheric narration sentence in the story's tone (third person).
Return ONLY JSON: {"<role id>": "<line>", ...}"""

JUDGE_PROMPT = """You are the casting director of a Bengali radio-drama company. Above are audition takes: \
each is labelled with the ROLE it is for and a TAKE id, and reads that role's audition line. Listen to every \
take and score how well it fits ITS role:
- fit: does it sound like this character (gender, age, personality, the way the brief says they should sound)?
- natural: does it sound like a human actor (not thin, squeaky, robotic, choppy)?
- bengali: does it sound native and fluent in Bengali?
Scores are 1-10. Then give one sentence on the best take for each role.
ROLES:
ROLES_JSON
Return ONLY JSON: {"scores": {"<take id>": {"fit": 0, "natural": 0, "bengali": 0}}, "notes": {"<role id>": "..."}}"""


def roles(bibles: list[dict]) -> list[dict]:
    """The narrator plus every character across the story's episodes (first appearance wins)."""
    out, seen = [{"id": "narrator", "name": "কথক", "gender": "male", "age_group": "adult", "importance": "lead",
                  "voice": "clear, warm, steady storyteller; outside the story"}], {"narrator"}
    for b in bibles:
        for c in b["characters"]:
            if c["id"] not in seen:
                seen.add(c["id"])
                out.append(c)
    return out


def lines(bibles: list[dict], story_excerpt: str = "") -> dict:
    b0 = bibles[0]
    brief = [{k: r.get(k) for k in ("id", "name", "gender", "age_group", "personality", "voice")} for r in roles(bibles)]
    user = (f"{LINES_PROMPT}\n\nSTORY: {b0.get('title')} ({b0.get('genre')}; {b0.get('tone')}; {b0.get('period')})\n"
            f"{b0.get('synopsis', '')}\n\nROLES:\n{json.dumps(brief, ensure_ascii=False, indent=1)}\n\n"
            + (f"FROM THE ORIGINAL:\n{story_excerpt[:6000]}" if story_excerpt else ""))
    text, _ = chat("glm5.3", "You are a meticulous Bengali radio-drama casting director.", user,
                   thinking="light", temperature=0.4, note="auditions: lines", timeout=180)
    got = _extract_json(text)
    return {r["id"]: str(got.get(r["id"]) or "").strip()[:120] for r in roles(bibles)}


def _general(role: dict, catalog: dict, n: int) -> list[tuple[str, float]]:
    """Best-rated general voices of the role's gender and age, by what Gemini heard of them."""
    want = AGE_WORDS.get(role.get("age_group", "adult"), ("adult",))
    pool = []
    for spk, v in catalog.items():
        h = v.get("listened") or {}
        if spk in BN_V4 or (h.get("gender") or v.get("gender")) != role.get("gender"):
            continue
        age_ok = any(w in str(h.get("age", "")).lower() for w in want)
        pool.append(((h.get("bengali") or 0) + (h.get("natural") or 0) + (1 if age_ok else 0), spk))
    pool.sort(reverse=True)
    return [(spk, 0.0) for _, spk in pool[:n]]


def shortlist(role: dict, catalog: dict) -> list[dict]:
    if role["id"] == "narrator":
        native = [("bimal_bn_suspense", 0.0), ("arnab_bn_conversation", -0.12)]
        general = _general({"gender": "male", "age_group": "adult"}, catalog, 1) + \
            _general({"gender": "female", "age_group": "adult"}, catalog, 1)
    else:
        native = NATIVE.get((role.get("gender"), role.get("age_group", "adult")), [])
        general = _general(role, catalog, TAKES_PER_ROLE)
    takes = []
    for spk, pitch in (native + general)[:TAKES_PER_ROLE]:
        model = "bulbul:v4-flash" if spk in BN_V4 else "bulbul:v3"
        tid = f"{role['id']}:{spk}{'' if pitch == 0 else f'{pitch:+.2f}'}"
        takes.append({"take": tid, "role": role["id"], "model": model, "speaker": spk, "pitch": pitch})
    return takes


def _voice(t: dict) -> dict:
    return {"model": t["model"], "speaker": t["speaker"], "pace": 1.0, "pitch": t["pitch"]}


def estimate(takes: list[dict], audition_lines: dict) -> float:
    return round(sum(uncached_chars(audition_lines[t["role"]], _voice(t), "neutral", AUDITION_PERF) * TTS_COST[t["model"]]
                     for t in takes if audition_lines.get(t["role"])), 2)


def record(takes: list[dict], audition_lines: dict) -> dict:
    clips = {}
    for t in takes:
        line = audition_lines.get(t["role"])
        if line:
            clips[t["take"]] = render_line(line, _voice(t), "neutral", AUDITION_PERF)[0]
    return clips


def judge(role_list: list[dict], takes: list[dict], clips: dict, audition_lines: dict) -> dict:
    brief = [{"role": r["id"], "name": r.get("name"), "gender": r.get("gender"), "age": r.get("age_group"),
              "personality": r.get("personality", ""), "should sound": r.get("voice", ""),
              "line": audition_lines.get(r["id"])} for r in role_list]
    audio = [(f"ROLE: {t['role']} · TAKE: {t['take']}", Path(clips[t["take"]])) for t in takes if t["take"] in clips]
    return gemini.ask(JUDGE_PROMPT.replace("ROLES_JSON", json.dumps(brief, ensure_ascii=False, indent=1)), audio,
                      temperature=0.2)


WEIGHT = {"lead": 1.3, "narrator": 1.1, "supporting": 1.0, "minor": 0.8}


def assign(role_list: list[dict], takes: list[dict], scores: dict) -> dict:
    """Best weighted total with one voice per role (pitch variants share a voice). Lead characters
    weigh most, then the narrator, then supporting and minor roles."""
    weight = {r["id"]: WEIGHT["narrator"] if r["id"] == "narrator" else WEIGHT.get(r.get("importance"), 1.0)
              for r in role_list}

    def score(t):
        s = scores.get(t["take"], {})
        return weight[t["role"]] * (2 * (s.get("fit") or 0) + (s.get("natural") or 0) + (s.get("bengali") or 0))
    options = {r["id"]: sorted([t for t in takes if t["role"] == r["id"]], key=score, reverse=True)[:3] for r in role_list}
    order = [r["id"] for r in role_list if options[r["id"]]]
    best, best_total = None, -1
    for combo in itertools.product(*(options[r] for r in order)):
        if len({t["speaker"] for t in combo}) < len(combo):
            continue
        total = sum(score(t) for t in combo)
        if total > best_total:
            best, best_total = combo, total
    if best is None:  # fewer voices than roles: allow sharing, but never with the narrator
        best = tuple(options[r][0] for r in order)
    return {t["role"]: t for t in best}


# ---------- the audition packet: any casting director can decide ----------
PACKET = "auditions"


def _evidence(clip: Path) -> dict:
    """What a casting director who can't listen can still use: measured pitch, pitch range, length."""
    import numpy as np
    from .dsp import SR, load
    x = load(clip).mean(axis=1)
    frame, hop, lo, hi = int(0.04 * SR), int(0.01 * SR), int(SR / 400), int(SR / 70)
    rms_all, f0 = float(np.sqrt(np.mean(x ** 2))) or 1e-9, []
    for i in range(0, len(x) - frame, hop):
        w = x[i:i + frame] * np.hanning(frame)
        if np.sqrt(np.mean(w ** 2)) < 0.3 * rms_all:
            continue
        ac = np.fft.irfft(np.abs(np.fft.rfft(w, 2 * frame)) ** 2)[:frame]
        if ac[0] > 0:
            ac = ac / ac[0]
            lag = lo + int(np.argmax(ac[lo:hi]))
            if ac[lag] > 0.45:
                f0.append(SR / lag)
    f0 = np.array(f0)
    return {"seconds": round(len(x) / SR, 2),
            "pitch_hz": round(float(np.median(f0))) if len(f0) else None,
            "pitch_range_semitones": round(float(12 * np.log2(np.percentile(f0, 90) / np.percentile(f0, 10))), 1)
            if len(f0) > 10 else None}


def prepare(bibles: list[dict], story_excerpt: str, out_dir: Path, audition_lines: dict | None = None) -> dict:
    """Record every take and write the audition packet (auditions/): the takes as WAV files grouped by
    role, manifest.json (roles, lines, takes, evidence), a listening page and instructions."""
    import shutil
    pkt = out_dir / PACKET
    pkt.mkdir(parents=True, exist_ok=True)
    role_list = roles(bibles)
    audition_lines = audition_lines or lines(bibles, story_excerpt)
    takes = [t for r in role_list for t in shortlist(r, load_catalog())]
    clips = record(takes, audition_lines)
    catalog = load_catalog()
    for t in takes:
        if t["take"] not in clips:
            continue
        f = pkt / t["role"] / (t["take"].split(":", 1)[1].replace("+", "_up").replace("-", "_down") + ".wav")
        f.parent.mkdir(exist_ok=True)
        shutil.copy(clips[t["take"]], f)
        t["file"] = str(f.relative_to(pkt))
        t["evidence"] = _evidence(f)
        t["earlier_listening"] = (catalog.get(t["speaker"], {}).get("listened") or {}).get("timbre", "")
    manifest = {"roles": [{k: r.get(k) for k in ("id", "name", "gender", "age_group", "importance", "personality", "voice")}
                          for r in role_list],
                "lines": audition_lines, "takes": [t for t in takes if "file" in t],
                "verdict_format": {"cast": {"<role id>": "<take id>"}, "notes": {"<role id>": "why"}}}
    (pkt / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    (pkt / "README.md").write_text(_instructions(manifest), encoding="utf-8")
    (pkt / "index.html").write_text(_listening_page(manifest), encoding="utf-8")
    return manifest


def _instructions(m: dict) -> str:
    rows = "\n".join(f"- `{r['id']}` ({r.get('name')}): {r.get('gender')}, {r.get('age_group')}; {r.get('voice', '')}"
                      for r in m["roles"])
    return f"""# Auditions

You are the casting director. Each folder holds the takes for one role, all reading that role's line
(see manifest.json). Listen to every take (or open index.html in a browser) and choose one take per role.

Only a casting director who can actually LISTEN may decide. If you are a coding agent that cannot
process audio, do not choose from the file names or the measurements: run

    python tools/shruti.py audition decide <project folder> --judge gemini

and Gemini will listen and cast. (The measurements in manifest.json are for reference only.)

Rules: one voice per role (variants of the same voice, e.g. arnab_up_0.10 and arnab_down_0.12, count as
the same voice), and the narrator must not share a voice with any character.

Roles:
{rows}

Write your decision to `verdict.json` next to this file, then apply it:

```json
{json.dumps({"cast": {r["id"]: "<take id from manifest.json>" for r in m["roles"]}, "notes": {r["id"]: "why" for r in m["roles"]}}, ensure_ascii=False, indent=1)}
```

    python tools/shruti.py audition apply <project folder>
"""


def _listening_page(m: dict) -> str:
    import html
    blocks = []
    for r in m["roles"]:
        takes = [t for t in m["takes"] if t["role"] == r["id"]]
        items = "".join(f"<li><code>{html.escape(t['take'])}</code><br><audio controls preload=none src='{html.escape(t['file'])}'></audio></li>"
                        for t in takes)
        blocks.append(f"<h2>{html.escape(str(r.get('name')))} <small>({html.escape(r['id'])})</small></h2>"
                      f"<p>{html.escape(str(r.get('voice', '')))}</p><p><i>{html.escape(m['lines'].get(r['id'], ''))}</i></p><ol>{items}</ol>")
    return ("<!doctype html><meta charset=utf-8><title>Auditions</title>"
            "<style>body{font:16px system-ui;max-width:860px;margin:2rem auto;padding:0 1rem}li{margin:.8rem 0}</style>"
            "<h1>Auditions</h1><p>Choose one take per role and write verdict.json (see README.md).</p>" + "".join(blocks))


def apply_verdict(out_dir: Path, verdict: dict, by: str) -> tuple[dict, dict]:
    """Check a casting decision and turn it into the cast. Raises ValueError with a clear message."""
    m = json.loads((out_dir / PACKET / "manifest.json").read_text())
    takes = {t["take"]: t for t in m["takes"]}
    chosen = verdict.get("cast") or {}
    missing = [r["id"] for r in m["roles"] if r["id"] not in chosen]
    unknown = [v for v in chosen.values() if v not in takes]
    if missing or unknown:
        raise ValueError(f"verdict incomplete: missing roles {missing}, unknown takes {unknown}")
    if any(takes[v]["role"] != role for role, v in chosen.items()):
        raise ValueError("a take was chosen for a role it did not audition for")
    speakers = [takes[v]["speaker"] for v in chosen.values()]
    if len(set(speakers)) < len(speakers):
        dup = sorted({s for s in speakers if speakers.count(s) > 1})
        if takes[chosen["narrator"]]["speaker"] in dup:
            raise ValueError(f"the narrator shares a voice with a character: {dup}")
        raise ValueError(f"one voice was chosen for several roles: {dup}")
    cast = {role: _voice(takes[v]) for role, v in chosen.items()}
    report = {"lines": m["lines"], "takes": m["takes"], "scores": verdict.get("scores", {}),
              "notes": verdict.get("notes", {}), "chosen": chosen, "by": by}
    (out_dir / "auditions.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    return cast, report


def decide_with_gemini(out_dir: Path) -> dict:
    """The built-in casting director: Gemini listens to the packet and the best overall cast is chosen."""
    m = json.loads((out_dir / PACKET / "manifest.json").read_text())
    clips = {t["take"]: out_dir / PACKET / t["file"] for t in m["takes"]}
    verdict = judge(m["roles"], m["takes"], clips, m["lines"])
    chosen = assign(m["roles"], m["takes"], verdict.get("scores", {}))
    return {"cast": {role: t["take"] for role, t in chosen.items()}, "notes": verdict.get("notes", {}),
            "scores": verdict.get("scores", {})}


def hold(bibles: list[dict], story_excerpt: str, out_dir: Path, audition_lines: dict | None = None) -> tuple[dict, dict]:
    """Prepare the packet and let Gemini decide, in one go."""
    prepare(bibles, story_excerpt, out_dir, audition_lines)
    return apply_verdict(out_dir, decide_with_gemini(out_dir), by=f"Gemini ({gemini.model()})")

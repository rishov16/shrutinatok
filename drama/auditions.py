"""Auditions: every story gets its cast the way a radio-drama company would cast it. Gemini is the
casting director, and it works the way a real one does: it listens, then calls voices back with notes.

The narrator is always Sarvam's Bimal (bimal_bn_suspense), decided by the user: the narrator is not auditioned,
and no character may be cast with Bimal's voice.

1. lines()         Sarvam 105B (reasoning on) writes one short audition line per character, in character
2. shortlist()     candidates per role: Sarvam's native Bengali voices first (with pitch variants for
                   age), then the best-rated general voices of the right gender
3. record()        every candidate reads its role's line (cached; re-runs are free)
4. cast_session()  Gemini listens to every take and scores it. Where no take is right yet, it calls a
                   Sarvam voice back with new settings (pitch, pace, expressiveness, or another voice),
                   hears the new takes next to the best so far, and repeats for a few rounds
5. assign()        the best overall cast: one voice per role, the narrator never shares a character's voice

estimate() gives the cost of the first hearing; callbacks are capped by a budget the caller sets.
"""
import itertools
import json
from pathlib import Path

from . import gemini
from .director import load_catalog
from .llm import _extract_json, chat
from .voice import BN_V4, TTS_COST, render_line, uncached_chars

AUDITION_PERF = {"pace": 0.95, "loudness": 1.0, "temperature": 0.75}
TAKES_PER_ROLE = 4           # the old fixed shortlist (kept as the fallback)
TAKES = {"lead": 8, "supporting": 5, "minor": 3}   # takes Gemini chooses per role, by importance
# The narrator of every drama (the user's decision, 2026-12-27). Reserved: no character may use this voice.
NARRATOR = {"model": "bulbul:v4-flash", "speaker": "bimal_bn_suspense", "pace": 1.0, "pitch": 0.0}

# Native Bengali voices and the variants worth hearing for each kind of role.
NATIVE = {
    ("male", "young"): [("arnab_bn_conversation", -0.12), ("arnab_bn_conversation", 0.0)],
    ("male", "adult"): [("arnab_bn_conversation", -0.12), ("arnab_bn_conversation", -0.06)],
    ("male", "middle_aged"): [("arnab_bn_conversation", -0.15)],
    ("male", "elderly"): [("arnab_bn_conversation", -0.18)],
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
line from the original story where the character speaks, if there is a good one.
Return ONLY JSON: {"<role id>": "<line>", ...}"""

LISTEN_PROMPT = """You are the casting director of a Bengali radio-drama company, in the middle of \
auditions. Above are takes: each is labelled with its ROLE, its TAKE id (T1, T2 ...; use exactly these ids \
in your answer) and the settings it was recorded with, and reads that role's audition line. Listen to every take. First describe in a few words what you \
actually hear (apparent age, pitch, timbre, delivery, any problem such as thin, nasal, squeaky, flat, \
rushed or artificial). Then score how well it fits ITS role (1-10). Be a strict casting director: 9-10 \
means a professional radio actor exactly right for this role, 7-8 good but not right yet, most takes 5-7:
- fit: does it sound like this character (gender, age, personality, the way the brief says they should sound)?
- natural: does it sound like a human actor (not thin, squeaky, robotic, choppy)?
- bengali: does it sound native and fluent in Bengali?
CALLBACK_RULES
ROLES:
ROLES_JSON
Return ONLY JSON: {"heard": {"<take id>": "what you hear"},
 "scores": {"<take id>": {"fit": 0, "natural": 0, "bengali": 0}},
 "notes": {"<role id>": "one sentence on the best take so far"},
 "callbacks": [{"role": "<role id>", "voice": "<voice id>", "pitch": 0.0, "pace": 1.0, "expressiveness": 0.0, "why": "..."}]}"""

CALLBACK_RULES = """
You can call Sarvam voices back. For a role where no take is right yet (the best fit is below 8, or you \
hear something a setting would fix), ask for up to N new takes. A callback names a voice from VOICES \
(the same voice again, or another) and the settings to record it with:
- pitch: -0.30 to +0.30 (0 is the voice's natural pitch; lower sounds older and heavier, higher younger and lighter)
- pace: 0.85 to 1.15 (1 is the voice's natural pace)
- expressiveness: -0.20 to +0.20 (more is livelier and more varied; less is steadier)
Change only what you can hear needs changing, and say why in a few words. For a lead role, try at \
least one callback in the first hearing even if a take is good: the best take with a setting that might \
make it better, or another voice, so the choice is tested. Never ask for a take that is \
already there. If every role has a take you would cast, ask for nothing.
One voice cannot play two roles (bimal_bn_suspense is the narrator's and is not available): if two roles \
want the same voice, find another voice (or a clearly different setting is not enough) for one of them.
VOICES:
VOICES_JSON"""
FINAL_HEARING = "\nThis is the final hearing: score the takes and return an empty callbacks list."

LEVERS = {"pitch": (-0.3, 0.3, 0.0), "pace": (0.85, 1.15, 1.0), "expressiveness": (-0.2, 0.2, 0.0)}
CALLBACKS_PER_ROLE = 2
ROUNDS = 4                 # callback rounds after the first hearing, at most (it stops when Gemini is satisfied)
GENERAL_VOICES = 4         # general voices of each gender Gemini may call, besides the native ones


def roles(bibles: list[dict]) -> list[dict]:
    """Every character across the story's episodes (first appearance wins). The narrator is not
    auditioned: it is always NARRATOR."""
    out, seen = [], {"narrator"}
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
    text, _ = chat("sarvam-105b", "You are a meticulous Bengali radio-drama casting director.", user,
                   thinking="light", temperature=0.4, note="auditions: lines", timeout=180)
    got = _extract_json(text)
    return {r["id"]: str(got.get(r["id"]) or "").strip()[:120] for r in roles(bibles)}


def _general(role: dict, catalog: dict, n: int) -> list[tuple[str, float]]:
    """Best-rated general voices of the role's gender and age, by what Gemini heard of them."""
    want = AGE_WORDS.get(role.get("age_group", "adult"), ("adult",))
    pool = []
    for spk, v in catalog.items():
        h = v.get("listened") or {}
        if spk in BN_V4 or spk == NARRATOR["speaker"] or (h.get("gender") or v.get("gender")) != role.get("gender"):
            continue
        age_ok = any(w in str(h.get("age", "")).lower() for w in want)
        pool.append(((h.get("bengali") or 0) + (h.get("natural") or 0) + (1 if age_ok else 0), spk))
    pool.sort(reverse=True)
    return [(spk, 0.0) for _, spk in pool[:n]]


BRIEF_PROMPT = """You are the casting director of a Bengali radio-drama company, in the tradition of the great \
Kolkata radio plays. For every role below, write a short casting brief: how this character should sound on the \
radio, the way a seasoned radio director would cast it (apparent age, register, timbre, warmth or edge, pace, \
accent or class, and how a Kolkata radio actor would play them). Two or three sentences each.
STORY: {{STORY}}
ROLES:
{{ROLES}}
Return ONLY JSON: {"<role id>": "<brief>", ...}"""

PICK_PROMPT = """You are the casting director of a Bengali radio-drama company. Choose which voices should \
audition for the role below. VOICES lists every voice you may use, with how it sounds (from an earlier \
listening) and how well it speaks Bengali. Pick the {{N}} voices most likely to fit the brief; a voice \
may appear twice with different pitch (-0.3 to +0.3; lower is older and heavier). Prefer variety: \
do not pick only near-identical voices.
ROLE: {{ROLE}}
BRIEF: {{BRIEF}}
VOICES:
{{VOICES}}
Return ONLY JSON: {"picks": [{"voice": "<voice id>", "pitch": 0.0, "why": "a few words"}, ...]}"""


def casting_briefs(role_list: list[dict], bible: dict) -> dict:
    """Gemini writes a casting brief for every role (text only)."""
    from . import gemini
    brief = [{k: r.get(k) for k in ("id", "name", "gender", "age_group", "importance", "personality", "voice")} for r in role_list]
    story = f"{bible.get('title')} ({bible.get('genre')}; {bible.get('tone')}; {bible.get('period')}). {bible.get('synopsis', '')}"
    try:
        got = gemini.ask(BRIEF_PROMPT.replace("{{STORY}}", story).replace("{{ROLES}}", json.dumps(brief, ensure_ascii=False, indent=1)),
                         temperature=0.4)
        return {r["id"]: str(got.get(r["id"]) or r.get("voice", "")) for r in role_list}
    except Exception as e:
        print(f"casting briefs skipped: {e}")
        return {r["id"]: r.get("voice", "") for r in role_list}


def catalog_view(catalog: dict, exclude: set) -> list[dict]:
    """Every voice Gemini may audition or call back: the native Bengali personas and all Bulbul v3 voices."""
    out = []
    for spk, v in catalog.items():
        if spk in exclude:
            continue
        h = v.get("listened") or {}
        out.append({"voice": spk, "kind": "native Bengali persona" if spk in BN_V4 else "Bulbul v3",
                    "gender": h.get("gender") or v.get("gender"), "age": h.get("age"), "sounds": h.get("timbre", ""),
                    "bengali": h.get("bengali"), "natural": h.get("naturalness"), "flaw": h.get("robotic", ""),
                    "suits": h.get("best_for", "")})
    return out


def shortlist_by_brief(role: dict, brief: str, catalog: dict, exclude: set, n: int) -> list[dict]:
    """Gemini picks the candidates from the whole catalogue (text only); the old shortlist fills any gap."""
    from . import gemini
    view = [v for v in catalog_view(catalog, exclude) if v["gender"] in (role.get("gender"), None)] or catalog_view(catalog, exclude)
    ok = {v["voice"] for v in view}
    takes, seen = [], set()
    try:
        got = gemini.ask(PICK_PROMPT.replace("{{N}}", str(n)).replace("{{BRIEF}}", brief)
                         .replace("{{ROLE}}", json.dumps({k: role.get(k) for k in ("id", "name", "gender", "age_group", "personality")}, ensure_ascii=False))
                         .replace("{{VOICES}}", json.dumps(view, ensure_ascii=False)), temperature=0.3)
        for p in got.get("picks", []) if isinstance(got.get("picks"), list) else []:
            spk = p.get("voice")
            try:
                pitch = round(min(0.3, max(-0.3, float(p.get("pitch", 0.0)))), 2)
            except (TypeError, ValueError):
                pitch = 0.0
            t = _take(role["id"], spk, pitch, round=1, why=str(p.get("why", ""))[:120]) if spk in ok else None
            if t and t["take"] not in seen:
                seen.add(t["take"])
                takes.append(t)
    except Exception as e:
        print(f"shortlist by brief skipped for {role['id']}: {e}")
    for t in shortlist(role, catalog):   # fill from the old shortlist if Gemini gave too few
        if len(takes) >= n:
            break
        if t["speaker"] not in exclude and t["take"] not in seen:
            seen.add(t["take"])
            takes.append(t)
    return takes[:n]


def _take(role: str, spk: str, pitch: float = 0.0, pace: float = 1.0, expr: float = 0.0, **extra) -> dict:
    tid = f"{role}:{spk}{'' if pitch == 0 else f'{pitch:+.2f}'}"
    tid += ("" if pace == 1.0 else f" pace {pace:.2f}") + ("" if expr == 0 else f" expr {expr:+.2f}")
    return {"take": tid, "role": role, "model": "bulbul:v4-flash" if spk in BN_V4 else "bulbul:v3",
            "speaker": spk, "pitch": pitch, "pace": pace, "expressiveness": expr, **extra}


def voices(catalog: dict, exclude: set | None = None) -> list[dict]:
    """The voices Gemini may call back: every voice in the catalogue except the reserved ones."""
    if exclude is not None:
        return [{"voice": v["voice"], "gender": v["gender"], "kind": v["kind"], "sounds": v["sounds"]}
                for v in catalog_view(catalog, exclude)]
    # (the earlier, shorter list)
    def sounds(spk):
        h = catalog.get(spk, {}).get("listened") or {}
        return h.get("timbre") or catalog.get(spk, {}).get("sarvam_notes", "")[:120]
    out = [{"voice": s, "gender": "male" if s != "roopa_bn_conversational" else "female",
            "kind": "native Bengali persona", "sounds": sounds(s)} for s in BN_V4 if s != NARRATOR["speaker"]]
    for g in ("male", "female"):
        out += [{"voice": s, "gender": g, "kind": "general voice", "sounds": sounds(s)}
                for s, _ in _general({"gender": g, "age_group": "adult"}, catalog, GENERAL_VOICES)]
    return out


def shortlist(role: dict, catalog: dict) -> list[dict]:
    native = NATIVE.get((role.get("gender"), role.get("age_group", "adult")), [])
    general = _general(role, catalog, TAKES_PER_ROLE)
    return [_take(role["id"], spk, pitch, round=1) for spk, pitch in (native + general)[:TAKES_PER_ROLE]]


def _voice(t: dict) -> dict:
    v = {"model": t["model"], "speaker": t["speaker"], "pace": t.get("pace", 1.0), "pitch": t["pitch"]}
    if t.get("expressiveness"):
        v["expressiveness"] = t["expressiveness"]
    return v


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


def listen(role_list: list[dict], takes: list[dict], clips: dict, audition_lines: dict, voice_list: list[dict],
           callbacks: int) -> dict:
    """One hearing: Gemini scores the takes and (unless callbacks is 0) asks for callbacks."""
    brief = [{"role": r["id"], "name": r.get("name"), "importance": r.get("importance"), "gender": r.get("gender"),
              "age": r.get("age_group"), "personality": r.get("personality", ""), "should sound": r.get("brief") or r.get("voice", ""),
              "line": audition_lines.get(r["id"])} for r in role_list]
    heard = [t for t in takes if t["take"] in clips]
    label = {f"T{i + 1}": t["take"] for i, t in enumerate(heard)}   # short ids Gemini can echo exactly
    audio = [(f"ROLE: {t['role']} · TAKE: T{i + 1} · voice {t['speaker']}, pitch {t['pitch']:+.2f}, "
              f"pace {t.get('pace', 1.0):.2f}, expressiveness {t.get('expressiveness', 0.0):+.2f}", Path(clips[t["take"]]))
             for i, t in enumerate(heard)]
    rules = (CALLBACK_RULES.replace("up to N", f"up to {callbacks}")
             .replace("VOICES_JSON", json.dumps(voice_list, ensure_ascii=False, indent=1))) if callbacks else FINAL_HEARING
    prompt = (LISTEN_PROMPT.replace("CALLBACK_RULES", rules)
              .replace("ROLES_JSON", json.dumps(brief, ensure_ascii=False, indent=1)))
    verdict = gemini.ask(prompt, audio, temperature=0.2)
    for key in ("heard", "scores"):   # back from T1, T2 ... to the take ids
        got = verdict.get(key) if isinstance(verdict.get(key), dict) else {}
        verdict[key] = {label.get(k.strip().split()[0].rstrip(":"), k) if k.strip() else k: v for k, v in got.items()}
    return verdict


def _callbacks(asked: list, role_list: list[dict], voice_list: list[dict], existing: set) -> list[dict]:
    """Gemini's callbacks, checked: known roles and voices, settings within range, no repeats."""
    ok_roles, ok_voices = {r["id"] for r in role_list}, {v["voice"] for v in voice_list}
    out, per_role = [], {}
    for c in asked if isinstance(asked, list) else []:
        role, spk = c.get("role"), c.get("voice")
        if role not in ok_roles or spk not in ok_voices or per_role.get(role, 0) >= CALLBACKS_PER_ROLE:
            continue
        lv = {}
        for k, (lo, hi, default) in LEVERS.items():
            try:
                lv[k] = round(min(hi, max(lo, float(c.get(k, default)))), 2)
            except (TypeError, ValueError):
                lv[k] = default
        t = _take(role, spk, lv["pitch"], lv["pace"], lv["expressiveness"], why=str(c.get("why", ""))[:200])
        if t["take"] in existing:
            continue
        existing.add(t["take"])
        per_role[role] = per_role.get(role, 0) + 1
        out.append(t)
    return out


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


def _save(t: dict, clip: Path, pkt: Path) -> None:
    import shutil
    name = t["take"].split(":", 1)[1]
    for a, b in ((" +", "_up"), (" -", "_down"), ("+", "_up"), ("-", "_down"), (" ", "_")):
        name = name.replace(a, b)
    f = pkt / t["role"] / f"{name}.wav"
    f.parent.mkdir(exist_ok=True)
    shutil.copy(clip, f)
    t["file"] = str(f.relative_to(pkt))


def _write_packet(pkt: Path, manifest: dict) -> None:
    (pkt / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))


def prepare(bibles: list[dict], story_excerpt: str, out_dir: Path, audition_lines: dict | None = None) -> dict:
    """Record the first round of takes into auditions/ (WAV files grouped by role, and manifest.json
    with the roles, lines and takes). Auditions run behind the scenes; nothing here is shown to the
    audience."""
    pkt = out_dir / PACKET
    pkt.mkdir(parents=True, exist_ok=True)
    role_list = roles(bibles)
    audition_lines = audition_lines or lines(bibles, story_excerpt)
    catalog, briefs = load_catalog(), casting_briefs(role_list, bibles[0])
    exclude = {NARRATOR["speaker"]}
    takes = []
    for r in role_list:
        r["brief"] = briefs.get(r["id"], "")
        takes += shortlist_by_brief(r, r["brief"], catalog, exclude, TAKES.get(r.get("importance"), 5))
    clips = record(takes, audition_lines)
    for t in takes:
        if t["take"] in clips:
            _save(t, clips[t["take"]], pkt)
    manifest = {"roles": [{k: r.get(k) for k in ("id", "name", "gender", "age_group", "importance", "personality", "voice", "brief")}
                          for r in role_list],
                "lines": audition_lines, "takes": [t for t in takes if "file" in t], "session": [],
                "exclude": sorted(exclude)}
    _write_packet(pkt, manifest)
    return manifest


def cast_session(out_dir: Path, rounds: int = ROUNDS, budget: float = 1.0, say=print) -> dict:
    """Gemini directs the auditions. Each round it hears the new takes next to the best take so far for
    each role, scores them, and calls voices back with new settings; the callbacks are recorded and
    heard in the next round. It stops when Gemini asks for nothing, after `rounds` callback rounds, or
    when the callbacks would go over `budget` (₹). Returns the verdict: cast, scores, notes, session."""
    pkt = out_dir / PACKET
    m = json.loads((pkt / "manifest.json").read_text())
    role_list = m["roles"]
    voice_list = voices(load_catalog(), set(m["exclude"])) if "exclude" in m else voices(load_catalog())
    clips = {t["take"]: pkt / t["file"] for t in m["takes"]}
    scores, notes, spent, session, unheard = {}, {}, 0.0, [], []
    new = list(m["takes"])
    for rnd in range(rounds + 1):
        final = rnd == rounds
        best = assign(role_list, m["takes"], scores) if scores else {}
        hearing = new + [t for t in best.values() if t not in new]
        hearing += [t for t in unheard if t not in hearing]   # takes Gemini left unscored last round, heard once more
        unheard = []
        say(f"Round {rnd + 1}: Gemini hears {len(hearing)} takes")
        verdict = listen(role_list, hearing, clips, m["lines"], voice_list, 0 if final else CALLBACKS_PER_ROLE)
        scores.update({k: v for k, v in (verdict.get("scores") or {}).items() if k in clips and isinstance(v, dict)})
        unheard = [t for t in hearing if t["take"] not in scores and t.get("relistened", 0) < 1]
        for t in unheard:
            t["relistened"] = t.get("relistened", 0) + 1
        notes.update(verdict.get("notes") or {})
        asks = [] if final else _callbacks(verdict.get("callbacks"), role_list, voice_list, set(clips))
        affordable = []
        for t in asks:
            cost = estimate([t], m["lines"])
            if spent + cost <= budget:
                affordable.append(t)
                spent += cost
        best_now = assign(role_list, m["takes"], scores)
        session.append({"round": rnd + 1, "heard": [t["take"] for t in hearing],
                        "scores": {t["take"]: scores.get(t["take"]) for t in hearing},
                        "heard_as": {t["take"]: (verdict.get("heard") or {}).get(t["take"]) for t in hearing},
                        "notes": verdict.get("notes") or {},
                        "best_so_far": {r: t["take"] for r, t in best_now.items()},
                        "callbacks": [{"take": t["take"], "why": t["why"]} for t in affordable],
                        "skipped_for_budget": [t["take"] for t in asks if t not in affordable],
                        "spent_on_callbacks": round(spent, 2)})
        for t in hearing:
            sc = scores.get(t["take"]) or {}
            say(f"    {t['take']:52} fit {sc.get('fit')} natural {sc.get('natural')} bengali {sc.get('bengali')}"
                f" · {(verdict.get('heard') or {}).get(t['take'], '')}")
        for role, note in (verdict.get("notes") or {}).items():
            say(f"    note · {role}: {note}")
        if not affordable and not unheard:
            break
        for t in affordable:
            say(f"  callback · {t['take']} · {t['why']}")
        got = record(affordable, m["lines"]) if affordable else {}
        new = []
        for t in affordable:
            if t["take"] in got:
                t["round"] = rnd + 2
                _save(t, got[t["take"]], pkt)
                clips[t["take"]] = pkt / t["file"]
                m["takes"].append(t)
                new.append(t)
        m["session"] = session
        _write_packet(pkt, m)
        if not new and not unheard:
            break
    m["session"] = session
    _write_packet(pkt, m)
    chosen = assign(role_list, m["takes"], scores)
    return {"cast": {role: t["take"] for role, t in chosen.items()}, "notes": notes, "scores": scores,
            "session": session, "callback_cost": round(spent, 2)}


def apply_verdict(out_dir: Path, verdict: dict, by: str) -> tuple[dict, dict]:
    """Check the casting decision and turn it into the cast. Raises ValueError with a clear message."""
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
    if NARRATOR["speaker"] in speakers:
        raise ValueError(f"{NARRATOR['speaker']} is the narrator's voice; no character may use it")
    if len(set(speakers)) < len(speakers):
        dup = sorted({s for s in speakers if speakers.count(s) > 1})
        raise ValueError(f"one voice was chosen for several roles: {dup}")
    cast = {"narrator": dict(NARRATOR)} | {role: _voice(takes[v]) for role, v in chosen.items()}
    report = {"lines": m["lines"], "takes": m["takes"], "scores": verdict.get("scores", {}),
              "notes": verdict.get("notes", {}), "chosen": chosen, "session": verdict.get("session", []),
              "callback_cost": verdict.get("callback_cost", 0.0), "by": by}
    (out_dir / "auditions.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    m["chosen"] = chosen
    _write_packet(out_dir / PACKET, m)
    return cast, report


def hold(bibles: list[dict], story_excerpt: str, out_dir: Path, audition_lines: dict | None = None,
         budget: float = 1.0, say=print) -> tuple[dict, dict]:
    """Record the first round, let Gemini direct the callbacks and cast, and check the result."""
    prepare(bibles, story_excerpt, out_dir, audition_lines)
    return apply_verdict(out_dir, cast_session(out_dir, budget=budget, say=say), by=f"Gemini ({gemini.model()})")


def recast(folder: Path, role_id: str, line: str, budget: float = 1.0, say=print, brief: str = "") -> dict:
    """Re-cast one role in a story that already has a cast: Gemini writes the role's brief, picks about
    eight candidates from the whole catalogue (never the narrator's voice or another character's), hears
    them read `line`, calls voices back, and the winner replaces the role's voice in cast.json."""
    bibles = [json.loads(p.read_text()) for p in sorted(folder.glob("ep*/bible.json"))]
    role = next(r for r in roles(bibles) if r["id"] == role_id)
    cast = json.loads((folder / "cast.json").read_text())
    exclude = {NARRATOR["speaker"]} | {v["speaker"] for r, v in cast.items() if r != role_id}
    role["brief"] = brief or casting_briefs([role], bibles[0]).get(role_id, "")
    say(f"Brief: {role['brief']}")
    takes = shortlist_by_brief(role, role["brief"], load_catalog(), exclude, TAKES.get(role.get("importance"), 5))
    say("Candidates: " + ", ".join(f"{t['take'].split(':', 1)[1]} ({t.get('why', '')})" for t in takes))
    work = folder / f"recast_{role_id}"
    pkt = work / PACKET
    pkt.mkdir(parents=True, exist_ok=True)
    lines_ = {role_id: line}
    clips = record(takes, lines_)
    for t in takes:
        if t["take"] in clips:
            _save(t, clips[t["take"]], pkt)
    manifest = {"roles": [{k: role.get(k) for k in ("id", "name", "gender", "age_group", "importance", "personality", "voice", "brief")}],
                "lines": lines_, "takes": [t for t in takes if "file" in t], "session": [], "exclude": sorted(exclude)}
    _write_packet(pkt, manifest)
    verdict = cast_session(work, budget=budget, say=say)
    take = verdict["cast"][role_id]
    m = json.loads((pkt / "manifest.json").read_text())
    t = next(x for x in m["takes"] if x["take"] == take)
    old = cast.get(role_id)
    cast[role_id] = _voice(t)
    (folder / "cast.json").write_text(json.dumps(cast, ensure_ascii=False, indent=1))
    rep = folder / "auditions.json"
    r = json.loads(rep.read_text()) if rep.exists() else {}
    r.setdefault("recasts", []).append({"role": role_id, "brief": role["brief"], "from": old, "to": cast[role_id],
                                        "take": take, "scores": verdict["scores"], "notes": verdict["notes"],
                                        "session": verdict["session"], "by": f"Gemini ({gemini.model()})"})
    rep.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    return {"take": take, "voice": cast[role_id], "previous": old, "scores": verdict["scores"], "notes": verdict["notes"],
            "candidates": [t["take"] for t in m["takes"]]}
